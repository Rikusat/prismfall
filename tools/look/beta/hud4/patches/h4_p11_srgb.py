# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 7（数で見つけた）: すりガラスの重ね（暗い色 18 %・白 6 %・斜めの反射・照り）を材の中で線形の色で行っていた =
   画面に出る色の空間（README の下見 = PIL と同じ）より白が強く効き、暗い背景ほど乳白になった（shot_Ab3/m_068 = 板の中 86, 88, 102 / 外 5, 18, 61）。
   → 重ねは画面の色の空間（暗い色 #0A0E16 = 0.039, 0.055, 0.086・post buffer の写しは画面の色のまま）で行い、出す時だけ 2.2 乗で線形へ（Slate が画面の色へ直す）。
   材の版 glass4-v2 / glass4p-v3・C++ の暗い色を画面の色の数へ"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/25_import_cc_ui_parts.py"
s = io.open(P, encoding="utf-8", newline="").read()


def r(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


r("return float4(P / max(A, 0.0001), saturate(A * Alpha));\n",
  "return float4(pow(max(P / max(A, 0.0001), 0.0), 2.2), saturate(A * Alpha));   // 🔴 重ねは画面の色の空間・出す時だけ線形へ（Slate が画面の色へ直す = README の下見と同じ重ね）\n")
r("    P = pow(max(acc / ws, 0.0001), 2.2) * m0; A = m0;   // 🔴 写しの色 = 画面に出る色 → 線形へ（Slate が出す時に画面の色へ直す = 2 重を防ぐ）\n",
  "    P = (acc / ws) * m0; A = m0;   // 🔴 写しの色 = 画面に出る色のまま（重ねも画面の色の空間・出す時に線形へ）\n")
r('g4_v = [("DarkCol", (0.0030, 0.0044, 0.0080, 1.0)),', 'g4_v = [("DarkCol", (0.039, 0.055, 0.086, 1.0)),')
r('"glass4-v1"', '"glass4-v2"')
r('"glass4p-v2"', '"glass4p-v3"')
io.open(P, "w", encoding="utf-8", newline="").write(s)

L = "XGearCCHUDLook.cpp"
c = load(L)
c = rep(c, "\t\tP.FillCol = FLinearColor(0.0030f, 0.0044f, 0.0080f, 1.f);   // #0A0E16（線形）\n",
        "\t\tP.FillCol = FLinearColor(0.039f, 0.055f, 0.086f, 1.f);   // #0A0E16（画面の色の数 = 材は画面の色の空間で重ねる）\n")
save(L, c)
commit()
print("OK srgb compose")
