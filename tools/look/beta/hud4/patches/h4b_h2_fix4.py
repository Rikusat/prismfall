# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 4: 全体の地図の上に、世界の中のサブ拠点の番号の印（桃色の「2」）が残った = 上の層（HudListTop）へ地図の後に描かれていた。
  → 全体の地図の間は、上の層のうち地図自身が描いた範囲だけを残す（地図を描く関数の始めと終わりで一覧の数を控え、フレームの終わりにその外を消す）。
    見本 = 全体の地図の間に見えるのは 上の得点・左下の体力の板・地図だけ。直し 1（帯を捨てる一覧へ）はこれで要らなくなるが、害は無いので残す。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "namespace { bool GH4FullMapOn = false; }\n",
        "namespace\n{\n\tbool GH4FullMapOn = false;\n"
        "\t// 🔴 段 H 直し 4: 全体の地図が上の層へ描いた範囲（板・字・線・折れ線・Over の始めと終わり）= その外は全体の地図の間は消す\n"
        "\tint32 GFmS[5] = { 0, 0, 0, 0, 0 }, GFmE[5] = { 0, 0, 0, 0, 0 };\n"
        "\tvoid FmCount(const FXGearCCHudList& Li, int32* Out) { Out[0] = Li.Plates.Num(); Out[1] = Li.Texts.Num(); Out[2] = Li.Lines.Num(); Out[3] = Li.Polys.Num(); Out[4] = Li.Over.Num(); }\n"
        "\ttemplate<typename T> void FmKeep(TArray<T>& A, int32 S0, int32 E0) { const int32 E1 = FMath::Clamp(E0, 0, A.Num()), S1 = FMath::Clamp(S0, 0, E1); if (E1 < A.Num()) { A.RemoveAt(E1, A.Num() - E1); } if (S1 > 0) { A.RemoveAt(0, S1); } }\n"
        "}\n")
s = rep(s, "\tif (!B) { return; }\n\tFTopLayer Tl(&HudListTop);\n",
        "\tif (!B) { return; }\n\tFTopLayer Tl(&HudListTop);\n"
        "\tFmCount(HudListTop, GFmS);   // 🔴 段 H 直し 4: 地図が描く範囲の始め\n"
        "\tstruct FFmEnd { FXGearCCHudList& Li; ~FFmEnd() { FmCount(Li, GFmE); } } FmEnd{ HudListTop };   // 終わり（関数を出る時）\n")
s = rep(s, "\tif (GH4FullMapOn && Canvas)\n\t{\n\t\tGH4FullMapOn = false;\n",
        "\tif (GH4FullMapOn && Canvas)\n\t{\n\t\tGH4FullMapOn = false;\n"
        "\t\tFmKeep(HudListTop.Plates, GFmS[0], GFmE[0]); FmKeep(HudListTop.Texts, GFmS[1], GFmE[1]); FmKeep(HudListTop.Lines, GFmS[2], GFmE[2]); FmKeep(HudListTop.Polys, GFmS[3], GFmE[3]); FmKeep(HudListTop.Over, GFmS[4], GFmE[4]);   // 🔴 段 H 直し 4: 上の層は地図だけ\n")
save(L, s)
commit()
print("OK h2 fix4")
