# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 2（撮った枚 shot_a1 を見て）:
   ① post buffer の写しの色 = 画面に出る色（sRGB）を、材が線形として出していた（Slate が画面の色へもう一度直す = 2 重で明るい）→ 2.2 乗で線形へ戻す（材の版 glass4p-v2）
   ② 得点の紋が HUD3 の得点の板より狭い（線 386 U / HUD3 578 U）→ 左右の半分に割り、翼の真ん中（絵の x 140〜235）だけ伸ばして 578 U にそろえる。得点 = 翼の窓の真ん中"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/25_import_cc_ui_parts.py"
s = io.open(P, encoding="utf-8", newline="").read()
a1 = "    P = (acc / ws) * m0; A = m0;\n"
b1 = "    P = pow(max(acc / ws, 0.0001), 2.2) * m0; A = m0;   // 🔴 写しの色 = 画面に出る色 → 線形へ（Slate が出す時に画面の色へ直す = 2 重を防ぐ）\n"
assert s.count(a1) == 1 and s.count('"glass4p-v1"') == 1
s = s.replace(a1, b1).replace('"glass4p-v1"', '"glass4p-v2"')
io.open(P, "w", encoding="utf-8", newline="").write(s)

C = "XGearCCHUDLook.cpp"
c = load(C)
c = rep(c, """		const float S = 0.46f * U, X0 = Cx - 432.f * S, Y0 = -4.f * U;
		H4Part(TEXT("score_emblem"), H4I_score_emblem, X0, Y0, S, 1.f, 1.f, !bMineBlue);
		FBigNum Bn;
		const int32 Sm = bMock ? 24 : FMath::FloorToInt(G->Score(Mine)), St = bMock ? 22 : FMath::FloorToInt(G->Score(Theirs));
		H4Text(Canvas, Cx - 245.f * S, Y0 + 62.f * S, FString::Printf(TEXT("%d"), Sm), Lift(CM, 0.45f), 34.f * U, 1);
		H4Text(Canvas, Cx + 245.f * S, Y0 + 62.f * S, FString::Printf(TEXT("%d"), St), Lift(CT, 0.45f), 34.f * U, 1);""",
        """		// 🔴 5 つ割り（shot_a1 = 線 386 U で HUD3 の得点の板 578 U より狭い）: 左右の半分（432 画素ずつ）を、翼の真ん中（絵の x 140〜235 = 上下の辺が水平な所）だけ伸ばす
		const float S = 0.46f * U, Y0 = -4.f * U, Hd = H4H[H4I_score_emblem_L] * S;
		const float HalfW = 432.f * S + (578.f * U - 838.f * S) * 0.5f;   // 半分の箱の幅 = 伸ばした分を左右に半分ずつ（線の幅 578 U = HUD3 の得点の板の線）
		const float CapOut = 140.f, CapIn = 432.f - 235.f;
		if (bMineBlue) { H4Part3(TEXT("score_emblem_L"), H4I_score_emblem_L, Cx - HalfW, Y0, HalfW, Hd, CapOut, CapIn); H4Part3(TEXT("score_emblem_R"), H4I_score_emblem_R, Cx, Y0, HalfW, Hd, CapIn, CapOut); }
		else { H4Part3(TEXT("score_emblem_ML"), H4I_score_emblem_ML, Cx - HalfW, Y0, HalfW, Hd, CapOut, CapIn); H4Part3(TEXT("score_emblem_MR"), H4I_score_emblem_MR, Cx, Y0, HalfW, Hd, CapIn, CapOut); }   // 自チームが赤 = 鏡の絵（左が赤の筋）
		FBigNum Bn;
		const int32 Sm = bMock ? 24 : FMath::FloorToInt(G->Score(Mine)), St = bMock ? 22 : FMath::FloorToInt(G->Score(Theirs));
		const float Xw = Cx - HalfW + CapOut * S + (HalfW - (CapOut + CapIn) * S) * 0.5f;   // 左の翼の窓の真ん中（伸ばした所の真ん中）
		H4Text(Canvas, Xw, Y0 + 62.f * S, FString::Printf(TEXT("%d"), Sm), Lift(CM, 0.45f), 34.f * U, 1);
		H4Text(Canvas, 2.f * Cx - Xw, Y0 + 62.f * S, FString::Printf(TEXT("%d"), St), Lift(CT, 0.45f), 34.f * U, 1);""")
save(C, c)
commit()
print("OK fix2")
