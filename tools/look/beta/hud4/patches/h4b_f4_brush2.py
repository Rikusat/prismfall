# -*- coding: utf-8 -*-
"""HUD4b 段 F4 の直しの 2: 握りを取り直す判定を「ブラシの ImageSize が変わった時」から「握っている資源の実寸（ActualSize）が今の絵の大きさと違う時」へ。
   前の判定 = 口 0 → 1 に途中で切り替えた時、前の作りが ImageSize だけ書き換えていた枠は「同じ大きさ」と見えて古い握りが残る（同じランの A-B-A が組めない）。
   資源の実寸と比べれば、口をいつ切り替えても次のフレームで直る（握りの無い枠は GetRenderingResource が今の大きさで握る）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

S = "XGearCCHudWidget.cpp"
s = load(S)
s = rep(s, "#include \"Brushes/SlateRoundedBoxBrush.h\"\n", "#include \"Brushes/SlateRoundedBoxBrush.h\"\n#include \"Rendering/SlateResourceHandle.h\"   // 🔴 HUD4b 段 F4: 握っている資源の実寸\n#include \"Textures/SlateShaderResource.h\"\n")
s = rep(s, "\t\tif (Br.ImageSize.Equals(Sz)) { return; }\n\t\tBr.ImageSize = Sz;\n\t\tif (GXGearCCHudBrushFix == 0) { return; }\n\t\tUObject* R = Br.GetResourceObject();\n",
        "\t\tBr.ImageSize = Sz;\n"
        "\t\tif (GXGearCCHudBrushFix == 0) { return; }\n"
        "\t\tconst FSlateResourceHandle& Hd = Br.GetRenderingResource();   // 握りが無ければ今の大きさで握る（= 合っている）\n"
        "\t\tconst FSlateShaderResourceProxy* Px = Hd.IsValid() ? Hd.GetResourceProxy() : nullptr;\n"
        "\t\tif (!Px || (Px->ActualSize.X == FMath::RoundToInt(Sz.X) && Px->ActualSize.Y == FMath::RoundToInt(Sz.Y))) { return; }\n"
        "\t\tUObject* R = Br.GetResourceObject();\n")
save(S, s)
commit()
print("OK f4 brush2")
