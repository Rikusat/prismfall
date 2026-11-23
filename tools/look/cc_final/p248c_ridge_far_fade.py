# -*- coding: utf-8 -*-
"""p248c — 遠くへ下げた山の影絵（_SILT）: 根元が雲海の上でまっすぐな硬い線で切れて「浮いた暗い板」に見えた（rf2 の上からの枚）
   → 雲の頂から上へ RidgeFarFade m かけて不透明度を 0 → 1（なめらか）= 霞から立ち上がる山。高さの幅 = MPC RidgeCol.a（C++ が書く）。
   既定の値を枚で決め直す: 距離 × 1.9・高さ × 0.8（前の仰角の約 4 割）・明るさ 1.5 / 1.9 / 2.4（真っ黒にしない = 前の R1 の暗さに近い菫）
   py -3 -X utf8 tools/look/cc_final/p248c_ridge_far_fade.py"""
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


edit(os.path.join(REPO, "tools", "ue", "18_build_cc_kit.py"), [
    ('VER = "BETA-B5"', 'VER = "BETA-B6"'),
    ("    one_minus = _un(m, unreal.MaterialExpressionOneMinus, k, -360, 300)\n"
     "    _out(_mul(m, _mask(m, rg, -560, 60, aa=True), one_minus, -220, 200), unreal.MaterialProperty.MP_OPACITY)\n",
     "    one_minus = _un(m, unreal.MaterialExpressionOneMinus, k, -360, 300)\n"
     "    # p248c: 雲の頂（CSeaRoot.x m）から上へ RidgeCol.a m かけて 0 → 1（なめらか）= 根元が硬い線で切れない\n"
     "    fade = _custom(m, \"float f = saturate((Pw.z * 0.01 - Root.x) / max(1.0, Col.a)); return f * f * (3.0 - 2.0 * f);\", unreal.CustomMaterialOutputType.CMOT_FLOAT1, \"RidgeFade\",\n"
     "                   [(\"Pw\", _ex(m, unreal.MaterialExpressionWorldPosition, -900, 500)), (\"Root\", _mpc_vec(m, mpc, \"CSeaRoot\", -900, 600)), (\"Col\", _mpc_vec(m, mpc, \"RidgeCol\", -900, 700))], -560, 560)\n"
     "    _out(_mul(m, _mul(m, _mask(m, rg, -560, 60, aa=True), one_minus, -220, 200), fade, -80, 300), unreal.MaterialProperty.MP_OPACITY)\n"),
])
edit(os.path.join(X, "XGearTuning.h"), [
    ("\t\t\tconstexpr float RidgeFarR        = 1.9f;\n\t\t\tconstexpr float RidgeFarZ        = 0.6f;\n",
     "\t\t\tconstexpr float RidgeFarR        = 1.9f;\n\t\t\tconstexpr float RidgeFarZ        = 0.8f;\n"),
    ("\t\t\tconstexpr float RidgeFarG1       = 1.00f; ", "\t\t\tconstexpr float RidgeFarFade     = 140.f;    // p248c: 雲の頂から上へ、この高さ m かけて不透明度 0 → 1（根元が霞から立ち上がる）\n\t\t\tconstexpr float RidgeFarG1       = 1.50f; "),
    ("\t\t\tconstexpr float RidgeFarG2       = 1.20f;\n\t\t\tconstexpr float RidgeFarG3       = 1.45f;\n",
     "\t\t\tconstexpr float RidgeFarG2       = 1.90f;\n\t\t\tconstexpr float RidgeFarG3       = 2.40f;\n"),
])
edit(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("XGearLookLB::P(TEXT(\"RidgeB\"), LBC::RidgeB) * RK, 1.f));",
     "XGearLookLB::P(TEXT(\"RidgeB\"), LBC::RidgeB) * RK,\n"
     "\t\t\t\t                                                                   FMath::Max(1.f, XGearLookLB::P(TEXT(\"RidgeFarFade\"), LBC::RidgeFarFade))));   // p248c: a = 遠い山の根元の溶ける高さ m（_SILT だけが読む）"),
])
print("p248c ok")
