# -*- coding: utf-8 -*-
"""p227c — 盤面の見えの直しの既定値（枚 b1・b2 を見て）: 雲海の明るい側 × 1.5・陰影 12 / 結晶の内側の光 = 芯を強く・中の散乱を弱く・コアの心臓を弱く（全体が色に染まった）・先を白く残す GlowTip。
   py -3 -X utf8 tools/look/cc_final/p227c_board_v2_tune.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:100]))
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit("XGearTuning.h", [
    ("\t\t\tconstexpr float CSeaRelief       = 6.0f;\n", "\t\t\tconstexpr float CSeaRelief       = 12.0f;\n"),
    ("\t\t\tconstexpr float CSeaLitK         = 1.0f;\n", "\t\t\tconstexpr float CSeaLitK         = 1.5f;\n"),
    ("\t\t\tconstexpr float GlowCore         = 3.0f;\n", "\t\t\tconstexpr float GlowCore         = 5.0f;\n"),
    ("\t\t\tconstexpr float GlowScat         = 0.5f;\n", "\t\t\tconstexpr float GlowScat         = 0.05f;\n"),
    ("\t\t\tconstexpr float GlowHeart        = 2.0f;\n", "\t\t\tconstexpr float GlowHeart        = 1.0f;\n"),
    ("\t\t\tconstexpr float GlowTreeHeart    = 2.0f;\n", "\t\t\tconstexpr float GlowTreeHeart    = 3.0f;\n\t\t\tconstexpr float GlowTip          = 1.6f;    // コアの心臓の光の高さの減り方（大きい = 先が白く残る）\n"),
])
edit("XGearCCBoardView.cpp", [
    ("\tMID->SetScalarParameterValue(TEXT(\"GlowHold\"), G.bWobble ? GXGearCCGlowHold : 0.f);\n",
     "\tMID->SetScalarParameterValue(TEXT(\"GlowHold\"), G.bWobble ? GXGearCCGlowHold : 0.f);\n"
     "\tMID->SetScalarParameterValue(TEXT(\"GlowTip\"), XGearLookLB::P(TEXT(\"GlowTip\"), LBC::GlowTip));\n"),
])
print("p227c ok")
