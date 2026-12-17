# -*- coding: utf-8 -*-
"""LOAD1 直し 3:
  ① 計器: 世界を読み込むたびに印 map_loaded を打ち、1 回だけの印を取り直す（製品の版の測り rec_s2 = 入る直前の世界の HUD が hud_first_client を付けてしまい、
     入った後の世界の「画が出た時」が取れなかった）
  ② 先読みに、盤面の見えの役と機体が最初に読む材を足す（製品の版 rec_s2 の画の直後のフレームの読み込み 4 つ + 空の材）:
     M_X1_Outline（機体の輪郭線）・MPC_XGearCC・M_CCK_MARK・/Game/XGear/CC/Sky の 5 つ（電光の輪・軽い雲・稲光と値の入れ物）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
F = load("XGearCCFrameRec.cpp")
F = rep(F, "\t\tFCoreDelegates::OnEnginePreExit.AddLambda(",
        "\t\tFCoreUObjectDelegates::PostLoadMapWithWorld.AddLambda([](UWorld* W) { GRec.Marked.Reset(); GRec.Lines.Add(FString::Printf(TEXT(\"M,%.4f,map_loaded\"), RecNow())); });   // 🔴 直し 3: 世界ごとに印を取り直す\n"
        "\t\tFCoreDelegates::OnEnginePreExit.AddLambda(")
save("XGearCCFrameRec.cpp", F)
P = load("XGearCCPreload.cpp")
P = rep(P, "\t\t\tTEXT(\"/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive\") };\n",
        "\t\t\tTEXT(\"/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive\"),\n"
        "\t\t\t// 🔴 直し 3: 盤面の見えの役と機体が最初に読む材（製品の版の画の直後のフレームに在った 4 つ + 空の材の置き場）\n"
        "\t\t\tTEXT(\"/Game/XGear/VFX2/M_X1_Outline.M_X1_Outline\"), TEXT(\"/Game/XGear/CC/Materials/MPC_XGearCC.MPC_XGearCC\"), TEXT(\"/Game/XGear/CC/KitMaterials/M_CCK_MARK.M_CCK_MARK\"),\n"
        "\t\t\tTEXT(\"/Game/XGear/CC/Sky/M_CC_NeonRing.M_CC_NeonRing\"), TEXT(\"/Game/XGear/CC/Sky/M_CC_SkyCloud.M_CC_SkyCloud\"), TEXT(\"/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky\"),\n"
        "\t\t\tTEXT(\"/Game/XGear/CC/Sky/M_CC_Lightning.M_CC_Lightning\"), TEXT(\"/Game/XGear/CC/Sky/MPC_XGearCCDark.MPC_XGearCCDark\") };\n")
save("XGearCCPreload.cpp", P)
commit()
print("OK l1 fix3")
