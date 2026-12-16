# -*- coding: utf-8 -*-
"""HUD4f 直し 2（build_f1 の画と見本の動画を並べて分かった物）
  ① 見本の流れの入れ替えの時刻 = 1.20 秒（見本の動画 = コマ 37〔1.233 秒〕で古い方が半分消えて新しい板が入り始める・コマ 96〔3.20 秒〕で消え終わる = 1.20 + 2.00）
  ② 撃破の知らせ・倒された時の札の字 = 暗い縁取りなし（見本の画 = 縁なし。README の「暗い色 28 %（後ろが何でも字が読めるように）」= 板が読ませる）。口 xgear.CCH4KillEdge 1 = HUD のふつうの縁取り"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

WH = load("XGearCCHudWidget.h")
WH = rep(WH, "float ClipY0 = 0.f, ClipY1 = 0.f, ClipX1 = 0.f;", "float ClipY0 = 0.f, ClipY1 = 0.f, ClipX1 = 0.f; bool bNoEdge = false; /* 🔴 HUD4f 直し 2: 暗い縁取りなし（撃破の知らせ = 見本）*/")
save("XGearCCHudWidget.h", WH)
W = load("XGearCCHudWidget.cpp")
W = rep(W, "FSlateFontInfo Fi = FontOf(PxL, (T.bSmall && XGearCCCfg::Hud4SmallEdge() != 0) ? 2 : ((T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1)), T.Face);",
        "FSlateFontInfo Fi = FontOf(PxL, T.bNoEdge ? 0 : ((T.bSmall && XGearCCCfg::Hud4SmallEdge() != 0) ? 2 : ((T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1))), T.Face);")
save("XGearCCHudWidget.cpp", W)

L = load("XGearCCHUDLook.cpp")
L = ins_after(L, "bool GTextBold = false;", ["bool GTextNoEdge = false;        // 🔴 HUD4f 直し 2: この間に足す字は暗い縁取りなし（撃破の知らせ）"])
L = rep(L, "T.bBold = GTextBold;", "T.bBold = GTextBold; T.bNoEdge = GTextNoEdge;")
L = rep(L, "\tint32 GXGearCCH4KillJpFace = 5;\n",
        "\tint32 GXGearCCH4KillEdge = 0;\n"
        "\tFAutoConsoleVariableRef CVarXGearCCH4KillEdge(TEXT(\"xgear.CCH4KillEdge\"), GXGearCCH4KillEdge, TEXT(\"CC HUD4f: 撃破の知らせ・倒された時の札の字の暗い縁取り（0 = 既定 = 見本どおり縁なし = 暗い板が読ませる / 1 = HUD のふつうの縁取り）\"));\n"
        "\tint32 GXGearCCH4KillJpFace = 5;\n")
L = rep(L, "\t\t\tconst float Pc = GTextClipX1;\n",
        "\t\t\tconst float Pc = GTextClipX1;\n"
        "\t\t\tconst bool Pe = GTextNoEdge;\n"
        "\t\t\tGTextNoEdge = (GXGearCCH4KillEdge == 0);   // 🔴 直し 2: 見本 = 縁なし\n")
L = rep(L, "\t\t\tGTextClipX1 = Pc;\n", "\t\t\tGTextClipX1 = Pc;\n\t\t\tGTextNoEdge = Pe;\n")
# ① 入れ替えの時刻 1.25 → 1.20
L = rep(L, "2 = 見本の動画の流れ（0 秒 SABLE → 1.25 秒 VESPER で入れ替え → 出る・4 秒ごと）", "2 = 見本の動画の流れ（0 秒 SABLE → 1.20 秒 VESPER で入れ替え → 出る・4 秒ごと）")
L = rep(L, "// 見本の場面: 1 = SABLE を 3 秒ごと / 2 = 見本の動画の流れ（0 秒 SABLE → 1.25 秒 VESPER で入れ替え）を 4 秒ごと",
        "// 見本の場面: 1 = SABLE を 3 秒ごと / 2 = 見本の動画の流れ（0 秒 SABLE → 1.20 秒 VESPER で入れ替え = 見本の動画のコマ 37・96）を 4 秒ごと")
L = rep(L, "\t\tif (GXGearCCH4KillMock >= 2 && Tm >= 1.25f)\n", "\t\tif (GXGearCCH4KillMock >= 2 && Tm >= 1.20f)\n")
L = rep(L, "\t\t\tAn = TEXT(\"VESPER\"); Al = H4KnLookAt(Tm - 1.25f); bA = Tm - 1.25f < 2.f;\n", "\t\t\tAn = TEXT(\"VESPER\"); Al = H4KnLookAt(Tm - 1.20f); bA = Tm - 1.20f < 2.f;\n")
L = rep(L, "\t\t\tif (Tm - 1.25f < 0.12f) { Bn = TEXT(\"SABLE\"); Bl = H4KnLookOld(H4KnLookAt(1.25f), Tm - 1.25f, K); bB = true; }\n",
        "\t\t\tif (Tm - 1.20f < 0.12f) { Bn = TEXT(\"SABLE\"); Bl = H4KnLookOld(H4KnLookAt(1.20f), Tm - 1.20f, K); bB = true; }\n")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hf fix2")
