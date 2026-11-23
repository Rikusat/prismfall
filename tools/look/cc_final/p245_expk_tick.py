# -*- coding: utf-8 -*-
"""p245 — 効果の明るさの倍率（p235 ExpK）を、効果が出た時だけでなく毎フレーム読む（1 秒の控え）。変わったら材の表（MPC）へすぐ書く。
   前 = 倍率を読み直すのは「効果を出した時・色の殻を塗る時・味方の影を出す時」だけ = 起動の直後に読んだ値（盤面 B で 1.569 = 後処理の偏りがまだ −1.40）が、
        誰かが撃つまで残りうる（色の殻は鍵が変わるまで塗り直さない）。
   + 撮るリグ: run_vfx.py に --map・--fr と、見え e1 / e0（xgear.CCFxExpAuto 1 / 0）。口は残るので、ほかの見えも ExpAuto 1 を書く。
   py -3 -X utf8 tools/look/cc_final/p245_expk_tick.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfx.cpp"), [
    ("void StageTick(UWorld* W, float Dt)\n{\n",
     "void StageTick(UWorld* W, float Dt)\n{\n"
     "\t// p245: 露出の倍率を毎フレーム読む（中は 1 秒の控え）。変わったら材の表へすぐ書く（誰かが撃つまで前の値が残らない）\n"
     "\tif (W && On(W))\n"
     "\t{\n"
     "\t\tconst float ExpK0 = GExpKCached;\n"
     "\t\tif (!FMath::IsNearlyEqual(ExpK0, ExpKImpl(W), 1e-3f)) { LastMpc = -100.f; PushTeamColors(W); }\n"
     "\t}\n"),
])
edit(os.path.join(REPO, "tools", "look", "beta", "vfx", "run_vfx.py"), [
    ('    ap.add_argument("--dist", default="18")\n',
     '    ap.add_argument("--dist", default="18")\n'
     '    ap.add_argument("--map", default="/Game/XGear/Maps/XGear_CCK_HaloB")   # 盤面 A = /Game/XGear/Maps/XGear_CC_BasinA\n'
     '    ap.add_argument("--fr", default="")   # 框の定義を替える（盤面 A = sa/chase/-206/0/0.07/0/-8/88）\n'),
    ('    look_cmd["p23"] = look_cmd["p7"].replace("xgear.CCFxP1 7", "xgear.CCFxP1 23")\n',
     '    look_cmd["p23"] = look_cmd["p7"].replace("xgear.CCFxP1 7", "xgear.CCFxP1 23")\n'
     '    # p245: 効果の明るさを露出に合わせる口（p235）。口は残る = どの見えも書く。e1 / e0 = 既定の見え（p7）で 入 / 切\n'
     '    look_cmd = {k: v + "|xgear.CCFxExpAuto 1" for k, v in look_cmd.items()}\n'
     '    look_cmd["e1"] = look_cmd["p7"]\n'
     '    look_cmd["e0"] = look_cmd["p7"].replace("xgear.CCFxExpAuto 1", "xgear.CCFxExpAuto 0")\n'),
    ('xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" ',
     'xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" '),
    ('"--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB"] + a.ready.split()', '"--field", "cc", "--map", a.map] + a.ready.split()'),
])
print("p245 ok")
