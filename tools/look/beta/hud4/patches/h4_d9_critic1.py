# -*- coding: utf-8 -*-
"""HUD4 段 D の直し（批評役 1 回目・critic/D_round1.md）:
   根 = 会議の色を画面の色（sRGB）の値のまま FLinearColor に書いた（段 C は線形の値）= 暗い地 #0A0E16 が明るい灰（線形 0.039 → 画面 0.22）・灰の字 #969EAC が白っぽい。
   1. DrawH4Meeting の中の数の色（白を除く）を MeetSRGB（画面の色 → 線形）へ。自チームの色の「白 15 % 混ぜ」も画面の色の空間で（LiftS）
   2. ロールの札 = 選んでいない札の印は白（H4L_）・味方が取った札は灰（明るさ 0.5）・空きの札は白い枠（0.75）/ 取られた札の枠は淡く
   3. ポインター = 矢印は自チームの色（縁は白）・押している間は塗りのある輪（自チームの色 30 %）+ 輪の線
   4. 盤面の名前 = 輪の線の上に乗らない所へ（盤面の絵の明るい帯を測った: コアの外の輪 = 64〜70 → 98・出撃の輪の外 = ±52・門 +56・中州 −50）
   5. 背景 = 暗い板の上に一様な暗さ #0A0E16 を 35 %（口 xgear.CCMeetDim）= 会議は出撃の場所（昼・明るい）の上に出る
   6. 時計の外の輪 = 2.2 px・白 100 %（灰に見えた）
   7. リグ = Z の後の枚（meet_2b_undo）と押している間の枚（meet_2a_drag = 指先の輪）を足す
   8. 見本の場面 = 目のステッカー（KLIO）を中州の上へ（中州の名前を隠した）"""
import re
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
i0 = s.index("void AXGearCCHUD::DrawH4Meeting(AXGearCCPawn* Me, float FadeK)")
i1 = s.index("void AXGearCCHUD::MeetMockFill(AXGearCCPawn* Me, float NowR)")
body = s[i0:i1]
n0 = len(re.findall(r"FLinearColor\((\d*\.\d+)f, (\d*\.\d+)f, (\d*\.\d+)f, ", body))
body = re.sub(r"FLinearColor\((\d*\.\d+)f, (\d*\.\d+)f, (\d*\.\d+)f, ", r"MeetSRGB(\1f, \2f, \3f, ", body)
print("画面の色 → 線形:", n0)
body = body.replace("\tconst FLinearColor CMl = Lift(CM, 0.15f);\n",
                    "\tconst FLinearColor CMl = LiftS(CM, 0.15f);   // 🔴 段 D 批評役 1 回目: 白 15 % 混ぜ = 画面の色の空間で\n", 1)
assert "LiftS(CM, 0.15f)" in body
body = body.replace("Lift(CT, 0.15f)", "LiftS(CT, 0.15f)")
# 1. 手（画面の色 → 線形・白へ寄せる）= 関数の頭
body = body.replace("\tusing namespace XGearCCHudPartsGen;\n\tif (!GL || !Me || !Canvas) { return; }\n",
                    "\tusing namespace XGearCCHudPartsGen;\n\tif (!GL || !Me || !Canvas) { return; }\n"
                    "\t// 🔴 段 D 批評役 1 回目: 会議の色は画面の色（sRGB・見本と layout.json の値）で書く → 線形へ（FLinearColor は線形 = そのまま書くと暗い地が明るい灰になった）\n"
                    "\tauto MeetSRGB = [](float R, float G, float B, float Al) { FLinearColor C = FLinearColor::FromSRGBColor(FColor(uint8(FMath::Clamp(R, 0.f, 1.f) * 255.f + 0.5f), uint8(FMath::Clamp(G, 0.f, 1.f) * 255.f + 0.5f), uint8(FMath::Clamp(B, 0.f, 1.f) * 255.f + 0.5f))); C.A = Al; return C; };\n"
                    "\tauto LiftS = [](const FLinearColor& C, float Kw) { const FColor S = C.ToFColor(true); FLinearColor O = FLinearColor::FromSRGBColor(FColor(uint8(S.R + (255 - S.R) * Kw), uint8(S.G + (255 - S.G) * Kw), uint8(S.B + (255 - S.B) * Kw))); O.A = C.A; return O; };\n", 1)
assert "auto MeetSRGB" in body
# 5. 背景の一様な暗さ
body = body.replace("\t\tLTex(0.f, 0.f, W, H, TEXT(\"H4R_respawn_dark_plate\"), FLinearColor(1.f, 1.f, 1.f, Ka));\n",
                    "\t\tLTex(0.f, 0.f, W, H, TEXT(\"H4R_respawn_dark_plate\"), FLinearColor(1.f, 1.f, 1.f, Ka));\n"
                    "\t\tconst float Dm = FMath::Clamp(XGearCCMeet::DimK(), 0.f, 0.9f);   // 🔴 段 D 批評役 1 回目: 会議は出撃の場所（昼・明るい）の上 = 一様な暗さを足す（口 xgear.CCMeetDim）\n"
                    "\t\tif (Dm > 0.f) { FXGearCCHudPlate Pd; Pd.Pos = FVector2f(0.f, 0.f); Pd.Size = FVector2f(W, H); Pd.Style = 0; Pd.Tint = MeetSRGB(0.039f, 0.055f, 0.086f, Dm * Ka); GL->Plates.Add(Pd); }\n", 1)
assert "XGearCCMeet::DimK()" in body
# 6. 時計の外の輪
body = body.replace("\t\tH3Arc(Cx, Cy, 50.f * K, 1.f, A(FLinearColor(1.f, 1.f, 1.f, 0.85f), 1.f), 1.6f * K);\n",
                    "\t\tH3Arc(Cx, Cy, 50.f * K, 1.f, A(FLinearColor(1.f, 1.f, 1.f, 1.f), 1.f), 2.2f * K);\n", 1)
# 4. 盤面の名前の置き場（Dy）
for a, b in (("196.f * Sy, 64.5f, 20.5f, -36.f, 2 }", "196.f * Sy, 64.5f, 20.5f, -52.f, 2 }"), ("-196.f * Sy, 33.5f, 20.5f, 34.f, 1 }", "-196.f * Sy, 33.5f, 20.5f, 52.f, 1 }"),
             ("-215.f, 0.f, 49.f, 19.5f, 40.f, 0 }", "-215.f, 0.f, 49.f, 19.5f, 56.f, 0 }"), ("215.f, 0.f, 49.5f, 20.5f, 40.f, 0 }", "215.f, 0.f, 49.5f, 20.5f, 56.f, 0 }"),
             ("0.f, 0.f, 33.f, 18.5f, 62.f, 0 }", "0.f, 0.f, 33.f, 18.5f, 98.f, 0 }"),
             ("-125.9f, -101.95f, 33.5f, 20.5f, -46.f, 0 }", "-125.9f, -101.95f, 33.5f, 20.5f, -50.f, 0 }"), ("-125.9f, 101.95f, 33.5f, 20.5f, -46.f, 0 }", "-125.9f, 101.95f, 33.5f, 20.5f, -50.f, 0 }")):
    assert body.count(a) == 1, a
    body = body.replace(a, b)
# 3. ポインター
body = body.replace("\t\tif (Pt.bDown) { H3Arc(P.X, P.Y, 22.f * K, 1.f, A(FLinearColor(CMl.R, CMl.G, CMl.B, 0.85f), 1.f), 2.f * K); }\n",
                    "\t\tif (Pt.bDown)   // 押している間 = 塗りのある輪（自チームの色 30 %）+ 輪の線\n"
                    "\t\t{\n"
                    "\t\t\tFXGearCCHudPlate Rg; Rg.Pos = FVector2f(P.X - 22.f * K, P.Y - 22.f * K); Rg.Size = FVector2f(44.f * K, 44.f * K); Rg.Style = 6; Rg.Ghost = 1.f; Rg.Chamfer = 22.f * K; Rg.Tint = A(FLinearColor(CM.R, CM.G, CM.B, 0.30f), 1.f); GL->Over.Add(Rg);\n"
                    "\t\t\tH3Arc(P.X, P.Y, 22.f * K, 1.f, A(FLinearColor(CMl.R, CMl.G, CMl.B, 0.95f), 1.f), 2.f * K);\n"
                    "\t\t}\n", 1)
body = body.replace("TEXT(\"H4MC_pointer_edge\"), A(CM, 1.f), 0.f, true);", "TEXT(\"H4MC_pointer_edge\"), A(FLinearColor(1.f, 1.f, 1.f, 0.95f), 1.f), 0.f, true);   // 縁 = 白", 1)
body = body.replace("TEXT(\"H4MC_pointer\"), A(FLinearColor::White, 1.f), 0.f, true);", "TEXT(\"H4MC_pointer\"), A(CMl, 1.f), 0.f, true);   // 矢印 = 自チームの色（見本）", 1)
assert "TEXT(\"H4MC_pointer\"), A(CMl, 1.f)" in body
# 2. ロールの札
old_card = ("\t\t\tDiamond(1534.f, Y + 59.f, 36.f, bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.30f : 0.60f), bMineR ? 1.8f : 1.3f);\n"
            "\t\t\tH4Img(H4LogoTeamNm(r, bBlue), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.55f : 1.f);")
assert body.count(old_card) == 1
body = body.replace(old_card,
                    "\t\t\tDiamond(1534.f, Y + 59.f, 36.f, bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.25f : 0.75f), bMineR ? 1.8f : 1.3f);\n"
                    "\t\t\tH4Img(bMineR ? H4LogoTeamNm(r, bBlue) : H4LogoNm(r), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.50f : 1.f);   // 🔴 批評役 1 回目: 選んでいない札の印 = 白（取られた札 = 灰）")
old_pl = "\t\t\t      bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.16f : 0.30f), bMineR ? 1.8f : 1.1f);"
assert body.count(old_pl) == 1
body = body.replace(old_pl, "\t\t\t      bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.16f : 0.75f), bMineR ? 1.8f : 1.3f);   // 空きの札 = 白い枠")
s = s[:i0] + body + s[i1:]
# 8. 見本の場面のステッカー（目 = 中州の上へ）
s = rep(s, "Sk(5, 747.f, 388.f, TEXT(\"KLIO\"));", "Sk(5, 747.f, 428.f, TEXT(\"KLIO\"));")
save(L, s)

H = "XGearCCMeet.h"
h = load(H)
h = rep(h, "\tfloat PxPerUnit();\n", "\tfloat PxPerUnit();\n\tfloat DimK();   // 🔴 段 D 批評役 1 回目: 暗い板の上に足す一様な暗さ（xgear.CCMeetDim・既定 0.35）\n")
save(H, h)
C = "XGearCCMeet.cpp"
c = load(C)
c = rep(c, "\tstatic float GXGearCCMeetShortSec = 5.f;\n",
        "\tstatic float GXGearCCMeetDim = 0.35f;\n"
        "\tstatic FAutoConsoleVariableRef CVarXGearCCMeetDim(TEXT(\"xgear.CCMeetDim\"), GXGearCCMeetDim, TEXT(\"CC HUD4 段 D: 会議の背景 = 暗い板（リスポーン待ちと同じ）の上に足す一様な暗さ #0A0E16 の不透明度（既定 0.35 = 出撃の場所の明るい昼でも見本の暗さ・0 = 板だけ）\"));\n"
        "\tstatic float GXGearCCMeetShortSec = 5.f;\n")
c = rep(c, "\tfloat PxPerUnit() { return GPx; }\n", "\tfloat PxPerUnit() { return GPx; }\n\tfloat DimK() { return GXGearCCMeetDim; }\n")
save(C, c)

G = "XGearCCGameMode.cpp"
g = load(G)
g = rep(g, " { 3.9f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT(\"離す（線 1）\") },",
        " { 3.3f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_2a_drag\") }, { 3.9f, 1, EKeys::LeftMouseButton, 0, 0, 0, 0, TEXT(\"離す（線 1）\") },")
g = rep(g, "\t\t{ 4.8f, 2, EKeys::Invalid, 0.46f, 0.86f, 0, 0, TEXT(\"カーソル → 盤面 (0.46, 0.86)\") },",
        "\t\t{ 4.55f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_2b_undo\") }, { 4.8f, 2, EKeys::Invalid, 0.46f, 0.86f, 0, 0, TEXT(\"カーソル → 盤面 (0.46, 0.86)\") },")
save(G, g)
commit()
print("OK d9 critic1")
