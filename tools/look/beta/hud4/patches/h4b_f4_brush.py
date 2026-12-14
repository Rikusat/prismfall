# -*- coding: utf-8 -*-
"""HUD4b 段 F4（Ric 2026-12-15・docs/94 §2.21）: すりガラスが板の形の外へ四角くはみ出す。

名指し（画素で切り分けた = tools/look/beta/hud4/REPORT_hud4b.md §F4）:
  - HUD3 の板の残り = 描いていない（[CC-HUD-RECT] の GLASS は中央の丸 1 つだけ）
  - 形の絵（_mask）が四角 = 違う（絵の四隅は 0・線に沿う。口 0 の塗りは形どおり）
  - ぼかしの窓が箱 = 1 枚ぼかし（口 2）のぼかしは形の内だけ（ぼかしだけの段で外の差 0）
  - 真の原因 = 使い回しのブラシ: FSlateBrush は最初に描いた時に握った資源（材 × 絵の大きさ）を持ち続ける
    （UE 5.7 SlateBrush.cpp UpdateRenderingResource = 握りが有効なら取り直さない・ImageSize を変えても捨てない）。
    すりガラスの材の枠（G4 / G4P / ガラスの板 7）は描く順で枠を使い回すので、枠が別の部品へ移ると
    3 つに割る板（Box）の端の幅が前の部品の絵の大きさで計算され、形の絵の真ん中（塗りつぶし）が端まで伸びた
    = 得点の紋・HP の板・撃破の札の端が四角くなった。割らない板（所持金・地図 = Image）は端の幅を使わないので形どおり。
    ランによって HP の板が出たり出なかったりした = 枠に最初に入った部品がランで違う。
  直し = 枠のブラシの大きさが変わったら資源の握りを捨てる（テクスチャの板 = 種類 3 は前からブラシを作り直していた = 同じ考え）。
  口 xgear.CCHudBrushFix（1 = 既定 = 直し / 0 = 前 = 握りを持ち続ける = 陰性対照）。
"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

S = "XGearCCHudWidget.cpp"
s = load(S)
s = rep(s, "static float GXGearCCHudBlurStr = 6.f;\n",
        "static float GXGearCCHudBlurStr = 6.f;\n"
        "static int32 GXGearCCHudBrushFix = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudBrushFix(TEXT(\"xgear.CCHudBrushFix\"), GXGearCCHudBrushFix,\n"
        "\tTEXT(\"CC HUD4b 段 F4（Ric 2026-12-15）: 使い回しの材のブラシの絵の大きさが変わったら資源の握りを捨てる（1 = 既定 / 0 = 前 = 最初の部品の大きさの握りを持ち続ける = 3 つに割る板の端の幅が狂い、すりガラスが板の外へ四角く出た）\"));\n")
s = rep(s, "\tint32 GFontSet = 0;   // β P2: 書体の組（0 = 前の書体）= HUD がフレームの頭で置く\n",
        "\tint32 GFontSet = 0;   // β P2: 書体の組（0 = 前の書体）= HUD がフレームの頭で置く\n"
        "\t// 🔴 HUD4b 段 F4（Ric 2026-12-15）: 使い回しの材のブラシの大きさを置く。FSlateBrush は最初の描きで握った資源（材 × 絵の大きさ）を持ち続ける\n"
        "\t//   （UE 5.7 SlateBrush.cpp UpdateRenderingResource = 握りが有効なら取り直さない）= 大きさが変わったら握りを捨てて取り直させる（種類 3 のテクスチャの板と同じ考え）\n"
        "\tint32 GBrushReset = 0;   // 記録: 握りを捨てた回数（10 秒ごとに HUD が読んで 0）\n"
        "\tvoid SizeBrush(FSlateBrush& Br, const FVector2D& Sz)\n"
        "\t{\n"
        "\t\tif (Br.ImageSize.Equals(Sz)) { return; }\n"
        "\t\tBr.ImageSize = Sz;\n"
        "\t\tif (GXGearCCHudBrushFix == 0) { return; }\n"
        "\t\tUObject* R = Br.GetResourceObject();\n"
        "\t\tBr.SetResourceObject(nullptr);\n"
        "\t\tBr.SetResourceObject(R);\n"
        "\t\t++GBrushReset;\n"
        "\t}\n")
# 種類 9（すりガラス）と 種類 7（ガラスの板の部品）の 2 か所
a9 = "\t\t\tconst float Tw = float(FMath::Max(1, Tm->GetSizeX())), Th = float(FMath::Max(1, Tm->GetSizeY()));\n\t\t\tBr.ImageSize = FVector2D(Tw, Th);\n"
assert s.count(a9) == 1, s.count(a9)
s = s.replace(a9, "\t\t\tconst float Tw = float(FMath::Max(1, Tm->GetSizeX())), Th = float(FMath::Max(1, Tm->GetSizeY()));\n\t\t\tSizeBrush(Br, FVector2D(Tw, Th));   // 🔴 HUD4b 段 F4: 枠が別の部品へ移ったら握りを取り直す\n")
n7 = s.count("\t\t\tBr.ImageSize = FVector2D(Tw, Th);\n")
assert n7 == 1, n7
s = s.replace("\t\t\tBr.ImageSize = FVector2D(Tw, Th);\n", "\t\t\tSizeBrush(Br, FVector2D(Tw, Th));   // 🔴 HUD4b 段 F4: 同じ（ガラスの板の部品も 3 つに割る）\n")
s = rep(s, "int32 UXGearCCHudWidget::FontSet() { return GFontSet; }\n",
        "int32 UXGearCCHudWidget::FontSet() { return GFontSet; }\n"
        "int32 UXGearCCHudWidget::TakeBrushResets() { const int32 N = GBrushReset; GBrushReset = 0; return N; }   // 🔴 HUD4b 段 F4: 握りを捨てた回数（読むと 0）\n")
save(S, s)

H = "XGearCCHudWidget.h"
h = load(H)
h = rep(h, "\tstatic bool BlurOn();",
        "\tstatic int32 TakeBrushResets();   // 🔴 HUD4b 段 F4: 使い回しのブラシの握りを捨てた回数（読むと 0）\n\tstatic bool BlurOn();")
save(H, h)
commit()
print("OK f4 brush")
