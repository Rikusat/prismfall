# -*- coding: utf-8 -*-
"""PKG1 計器 5: ストアの長押しの輪の先読みを「絵を読むだけ」に替える（既定 1）。
  見つけた事（build_k3・開発の版のいつもの撮り方 3 本）: 先読みが「見えない色の板を 1 枚描く」形だと、昼の組の 5 場面で、輪でない所の細い線に 32〜35 画素の差が出た
  （xgear.CCH4RadialWarm 0 で 8 場面とも差 0 に戻る）= 見えない板でも、ほかの HUD の線の描かれ方に触る。
  口: 0 = 前の作り（初めて輪を出した時に読む）/ 1 = 絵 2 つを読むだけ（既定）/ 2 = 読む + 見えない色の板を最初の 30 回描く（前の既定 = 比べる用）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCHUDLook.cpp")
P = rep(P, "static int32 GXGearCCH4RadialWarm = 30;", "static int32 GXGearCCH4RadialWarm = 1;")
P = rep(P, "TEXT(\"CC PKG1: ストアの長押しの輪の先読み = 世界ごとに最初の N 回、輪の絵を読んで満ちを見えない色で描く（既定 30・0 = 前の作り = 初めて輪を出した時に読む）\")",
        "TEXT(\"CC PKG1: ストアの長押しの輪の先読み。0 = 前の作り（初めて輪を出した時に読む）/ 1 = 世界の始めに輪の絵 2 つを読むだけ（既定）/ 2 = 読む + 満ちを見えない色で最初の 30 回描く（比べる用 = ほかの線に 32〜35 画素の差が出た）\")")
A = ("\t\tif (WarmN < GXGearCCH4RadialWarm && GL)   // 描く一覧が無い回は数えない（空の間に使い切らない = 監査 pkg1b 問い d）\n"
     "\t\t{\n"
     "\t\t\t++WarmN;\n"
     "\t\t\tUXGearCCHudWidget::PartTex(FName(TEXT(\"H4S_store_hold_ring_track\")));\n"
     "\t\t\tH4Radial(TEXT(\"H4S_store_hold_ring_fill\"), 80.f * Kp, 80.f * Kp, 54.f * Kp, 0.6f, FLinearColor(1.f, 1.f, 1.f, 0.f));\n"
     "\t\t\tif (WarmN == 1) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] 長押しの輪の先読み: 輪の絵と満ちの材を、最初の %d 回 見えない色で描く（xgear.CCH4RadialWarm）\"), GXGearCCH4RadialWarm); }\n"
     "\t\t}\n")
assert P.count(A) == 1, P.count(A)
P = P.replace(A,
              "\t\tif (GXGearCCH4RadialWarm >= 1 && WarmN < 30 && GL)   // 描く一覧が無い回は数えない（監査 pkg1b 問い d）\n"
              "\t\t{\n"
              "\t\t\t++WarmN;\n"
              "\t\t\tif (WarmN == 1)\n"
              "\t\t\t{\n"
              "\t\t\t\tUTexture2D* Wt = UXGearCCHudWidget::PartTex(FName(TEXT(\"H4S_store_hold_ring_track\")));\n"
              "\t\t\t\tUTexture2D* Wf = UXGearCCHudWidget::PartTex(FName(TEXT(\"H4S_store_hold_ring_fill\")));\n"
              "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] 長押しの輪の先読み（xgear.CCH4RadialWarm %d）: 輪の絵 2 つを読んだ（枠 %s・満ち %s）%s\"), GXGearCCH4RadialWarm, Wt ? TEXT(\"在る\") : TEXT(\"🔴 無い\"), Wf ? TEXT(\"在る\") : TEXT(\"🔴 無い\"),\n"
              "\t\t\t\t       GXGearCCH4RadialWarm >= 2 ? TEXT(\"・満ちを見えない色で 30 回描く\") : TEXT(\"・描かない\"));\n"
              "\t\t\t}\n"
              "\t\t\tif (GXGearCCH4RadialWarm >= 2) { H4Radial(TEXT(\"H4S_store_hold_ring_fill\"), 80.f * Kp, 80.f * Kp, 54.f * Kp, 0.6f, FLinearColor(1.f, 1.f, 1.f, 0.f)); }\n"
              "\t\t}\n")
P = rep(P, "//    直し = 世界ごとに最初の N 回、輪の絵を読み、満ちを見えない色（不透明度 0）で 1 枚描いておく。0 = 前の作り（陰性対照）",
        "//    直し = 世界の始めに輪の絵 2 つを読んでおく（描かない）。0 = 前の作り（陰性対照）/ 2 = 読む + 満ちを見えない色で 30 回描く（最初の直し = ほかの HUD の細い線に 32〜35 画素の差が出た = 既定にしない）")
save("XGearCCHUDLook.cpp", P)
P = load("XGearCCProbe.cpp")
P = rep(P, 'TEXT("ストアの長押しの輪の先読みの回数（0 = 前の作り = 陰性対照）")', 'TEXT("ストアの長押しの輪の先読み（0 = 前の作り = 陰性対照 / 1 = 絵を読むだけ = 既定 / 2 = 読む + 見えない色で描く）")')
save("XGearCCProbe.cpp", P)
commit()
print("OK k5 warm")
