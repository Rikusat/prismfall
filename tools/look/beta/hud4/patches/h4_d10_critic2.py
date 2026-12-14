# -*- coding: utf-8 -*-
"""HUD4 段 D の直し（批評役 2 回目・critic/D_round2.md）:
   1. 盤面の明るい輪と道が自チームの色の軌道と同じ系統 = 軌道が浮かない → 盤面の絵を灰へ（h4_meet_assets.py = 明るさの灰 × 冷たい色・チーム B で 180° 回しても色の意味が逆にならない）
   2. 取られた札のロゴが暗い灰 → 白のまま（字は灰）/ チームの行のひし形の枠 = 自チームの色・1.6 px・ロゴ 40 px
   3. ポインターの名前の札 = 指先の右・矢印の中ほど（置いた時にステッカーの名前とぶつかった）・ロールの印を大きく（18 px）
   4. 背景の一様な暗さ 0.35 → 0.5（明るい場面でステッカーの棚の裏が明るい）/ 方眼 3.5 % → 6 %（ほとんど見えない）
   5. 左上の盤面の行 = 灰（見本）/ 見出しの線の端の輪 = 大きく（5.5 / 3.2）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tif (M.Role >= 0) { Diamond(67.f, Y + 28.f, 21.f, M.bMe ? CMl : FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.3f); H4Img(H4LogoTeamNm(M.Role, bBlue), PX(67.f), PY(Y + 28.f), 36.f * K, Ka); }",
        "\t\tif (M.Role >= 0) { Diamond(67.f, Y + 28.f, 22.f, CMl, 1.6f); H4Img(H4LogoTeamNm(M.Role, bBlue), PX(67.f), PY(Y + 28.f), 40.f * K, Ka); }   // 🔴 批評役 D 2 回目: 枠 = 自チームの色（見本）")
s = rep(s, "H4Img(bMineR ? H4LogoTeamNm(r, bBlue) : H4LogoNm(r), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.50f : 1.f);",
        "H4Img(bMineR ? H4LogoTeamNm(r, bBlue) : H4LogoNm(r), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.90f : 1.f);   // 🔴 批評役 D 2 回目: 取られた札もロゴは白（字は灰）")
s = rep(s, "\t\tconst float Tx = P.X + 18.f * K, Ty = P.Y + 22.f * K;", "\t\tconst float Tx = P.X + 20.f * K, Ty = P.Y + 8.f * K;   // 🔴 批評役 D 2 回目: 指先の右・矢印の中ほど（下の名前とぶつからない）")
s = rep(s, "\t\tif (Pt.Role >= 0) { H4Img(H4LogoTeamNm(Pt.Role, bBlue), Tx + 11.f * K, Ty, 16.f * K, Ka, true); }",
        "\t\tif (Pt.Role >= 0) { H4Img(H4LogoTeamNm(Pt.Role, bBlue), Tx + 12.f * K, Ty, 19.f * K, Ka, true); }")
s = rep(s, "Gx += 48.f) { Line(Gx, 152.f, Gx, 1016.f, FLinearColor(1.f, 1.f, 1.f, 0.035f), 1.f); }", "Gx += 48.f) { Line(Gx, 152.f, Gx, 1016.f, FLinearColor(1.f, 1.f, 1.f, 0.06f), 1.f); }")
s = rep(s, "Gy += 48.f) { Line(472.f, Gy, 1448.f, Gy, FLinearColor(1.f, 1.f, 1.f, 0.035f), 1.f); }", "Gy += 48.f) { Line(472.f, Gy, 1448.f, Gy, FLinearColor(1.f, 1.f, 1.f, 0.06f), 1.f); }")
s = rep(s, "MeetSRGB(0.70f, 0.74f, 0.81f, 1.f)", "MeetSRGB(0.60f, 0.63f, 0.68f, 1.f)")
s = rep(s, "\t\tH4Dot(PX(L1), PY(Ly), 4.2f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.f));\n\t\tH4Dot(PX(L1), PY(Ly), 2.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f));",
        "\t\tH4Dot(PX(L1), PY(Ly), 5.5f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.75f), 1.f));\n\t\tH4Dot(PX(L1), PY(Ly), 3.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f));")
s = rep(s, "{ H4Dot(PX(Xd), PY(128.f), 4.2f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.f)); H4Dot(PX(Xd), PY(128.f), 2.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f)); }",
        "{ H4Dot(PX(Xd), PY(128.f), 5.5f * K, A(FLinearColor(1.f, 1.f, 1.f, 0.75f), 1.f)); H4Dot(PX(Xd), PY(128.f), 3.4f * K, A(MeetSRGB(0.04f, 0.055f, 0.086f, 1.f), 1.f)); }")
save(L, s)
C = "XGearCCMeet.cpp"
c = load(C)
c = rep(c, "\tstatic float GXGearCCMeetDim = 0.35f;\n", "\tstatic float GXGearCCMeetDim = 0.5f;   // 🔴 批評役 D 2 回目: 0.35 → 0.5\n")
c = rep(c, "（既定 0.35 = 出撃の場所の明るい昼でも見本の暗さ・0 = 板だけ）", "（既定 0.5 = 出撃の場所の明るい昼でも見本の暗さ・0 = 板だけ）")
save(C, c)
commit()
print("OK d10 critic2")
