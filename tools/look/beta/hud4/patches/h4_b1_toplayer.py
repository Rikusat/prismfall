# -*- coding: utf-8 -*-
"""HUD4 段 B の差し込み 1: ウィジェットの「上の層」Top（HUD の字より上に描く一覧）= R のストアの画面（暗い幕の上にストアだけ明るく）・段 C のリスポーン待ち・段 D の作戦会議に使う。
   描きの手順（板 → 折れ線 → 線 → 線の上の板 → 字）を PaintList に分け、List → Top の順に 2 回。HUD は HudListTop を持ち、FTopLayer の間は GL がそちらを指す。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCHudWidget.h"
h = load(H)
h = rep(h, "\tvoid ClearList() { List.Reset(); }",
        "\tvoid ClearList() { List.Reset(); Top.Reset(); }\n"
        "\tvoid SetTop(FXGearCCHudList&& In) { Top = MoveTemp(In); }   // 🔴 HUD4 段 B: 上の層（HUD の字より上 = R のストアの画面・リスポーン待ち・作戦会議）")
h = rep(h, "\tint32 PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const;\n\tFXGearCCHudList List;",
        "\tint32 PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const;\n"
        "\tint32 PaintList(const FXGearCCHudList& Li, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const;   // 🔴 HUD4 段 B: 1 つの一覧を描く（List と Top）\n"
        "\tFXGearCCHudList List;\n"
        "\tFXGearCCHudList Top;   // 🔴 HUD4 段 B: 上の層")
save(H, h)

C = "XGearCCHudWidget.cpp"
c = load(C)
c = rep(c, "\tif (List.Num() == 0) { return L; }\n\tconst float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標\n\tif (!bMatTried)",
        "\tif (List.Num() == 0 && Top.Num() == 0) { return L; }\n\tif (!bMatTried)")
SPLIT = "\t// ---- 板と部品（順に 1 層ずつ = 重なりの順を保つ）----\n\tL = PaintPlates(List.Plates, G, Out, L, NPlate, NIcon, NSkill, NGlassP);\n"
assert c.count(SPLIT) == 1
i = c.index(SPLIT)
head, tail = c[:i], c[i + len(SPLIT):]
# tail = 前の NativePaint の残り（折れ線から字まで + return L; + }）= PaintList の中身へ（List. → Li.）
for a in ("List.Polys", "List.Lines", "List.Over", "List.Texts"):
    assert a in tail, a
tail = tail.replace("List.Polys", "Li.Polys").replace("List.Lines", "Li.Lines").replace("List.Over", "Li.Over").replace("List.Texts", "Li.Texts")
assert "List." not in tail.split("\n}\n")[0], "List. が残る"
new_head = head + ("\tL = PaintList(List, G, Out, L, NPlate, NIcon, NSkill, NGlassP);\n"
                   "\tif (Top.Num() > 0) { L = PaintList(Top, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }   // 🔴 HUD4 段 B: 上の層 = HUD の字より上\n"
                   "\treturn L;\n}\n\n"
                   "int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& Li, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const\n{\n"
                   "\tconst float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標\n"
                   "\t// ---- 板と部品（順に 1 層ずつ = 重なりの順を保つ）----\n"
                   "\tL = PaintPlates(Li.Plates, G, Out, L, NPlate, NIcon, NSkill, NGlassP);\n")
c = new_head + tail
save(C, c)

HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tFXGearCCHudList HudList;\n", "\tFXGearCCHudList HudList;\n\tFXGearCCHudList HudListTop;   // 🔴 HUD4 段 B: 上の層（R のストアの画面・リスポーン待ち・作戦会議）= ウィジェットが HUD の字より上に描く\n")
save(HH, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tstruct FTrack { float Prev; explicit FTrack(float K) : Prev(GTrack) { GTrack = K; } ~FTrack() { GTrack = Prev; } };\n",
        "\tstruct FTrack { float Prev; explicit FTrack(float K) : Prev(GTrack) { GTrack = K; } ~FTrack() { GTrack = Prev; } };\n"
        "\t// 🔴 HUD4 段 B: 上の層へ描く間（GL = HUD の HudListTop）。一覧が無いフレーム（GL = nullptr）は何もしない\n"
        "\tstruct FTopLayer { FXGearCCHudList* Prev; explicit FTopLayer(FXGearCCHudList* T) : Prev(GL) { if (GL && T) { GL = T; } } ~FTopLayer() { GL = Prev; } };\n")
s = rep(s, "\tHudList.Reset();\n\tGL = bList ? &HudList : nullptr;\n", "\tHudList.Reset();\n\tHudListTop.Reset();   // 🔴 HUD4 段 B: 上の層\n\tGL = bList ? &HudList : nullptr;\n")
s = rep(s, "\tif (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); } }",
        "\tif (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); HudW->SetTop(MoveTemp(HudListTop)); } }   // 🔴 HUD4 段 B: 上の層も渡す")
save(L, s)
commit()
print("OK toplayer (HudW へ渡す所は b2)")
