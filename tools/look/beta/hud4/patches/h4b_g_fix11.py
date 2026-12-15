# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 11（直し 10 の枚を刻みの時刻で見本と並べた残り）:
  妨害: 見本の崩れは 0.85 秒まで強く → 0.9〜1.3 秒で目に見える崩れが引き → 1.3〜1.75 秒は細かい粒だけ（直し 10 の差の平均は粒の残りまで数えた）
        → 強さ = 0.85 秒まで 1 → 1.30 秒で 0.25 → 1.75 秒で 0 /
        字を横 3 本の帯へ裂いて別々にずらす（見本 = 字が横の帯で切れてずれる・体力の数はずれを小さく = 読める）= 字に切り抜きの帯（ClipY0/1）を足した /
        スキルの絵を横 5 本へ裂いてずらし、元の絵は暗く（見本 = 形が読めないほど）/
        細かい明暗の粒 = 粒の絵 T_CC_H4MO_jam_noise（512・種を固定 = scripts/h4_jam_noise.py）を塊ごとに 50 ms ごとに場所を変えて白と暗の 2 回（前 = 箱の粒 360 個 = 見本より疎ら）
  危険の縁: 刻みで測った = 定常 137.7（見本 146.2）・光の山 196（見本 215）→ 0.66 + 0.31 → 0.75 + 0.44・明るくなる 0.47 → 0.40 秒"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

Hh = "XGearCCHudWidget.h"
h = load(Hh)
h = rep(h, "float Hollow = 0.f; /* 🔴 HUD4b 段 G 直し 7: Hollow = 輪郭だけ（0〜1）*/",
        "float Hollow = 0.f; /* 🔴 HUD4b 段 G 直し 7: Hollow = 輪郭だけ（0〜1）*/ float ClipY0 = 0.f, ClipY1 = 0.f; /* 🔴 HUD4b 段 G 直し 11: 横の帯だけ描く（画素の y・ClipY1 > ClipY0 のとき = 妨害の裂け）*/")
save(Hh, h)

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\t\t// p228: 名札の字（Face 1 = 細い書体）= 1 画素の暗い縁 + 影（1 画素ずらした暗い字を 1 層下に）。太い縁は細い線を呑むので 1 画素まで\n",
        "\t\t// 🔴 HUD4b 段 G 直し 11: 字の横の帯だけを描く（妨害の裂け = ClipY1 > ClipY0）。帯の外は描かない = 3 本に裂いた字を別々にずらせる\n"
        "\t\tstruct FTextClip\n"
        "\t\t{\n"
        "\t\t\tFSlateWindowElementList& O; bool b;\n"
        "\t\t\tFTextClip(FSlateWindowElementList& InO, const FGeometry& Gm, const FXGearCCHudText& Tt, float Iv) : O(InO), b(Tt.ClipY1 > Tt.ClipY0)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (!b) { return; }\n"
        "\t\t\t\tconst FVector2D A = Gm.LocalToAbsolute(FVector2D(0.0, double(Tt.ClipY0 * Iv))), B = Gm.LocalToAbsolute(FVector2D(double(Gm.GetLocalSize().X), double(Tt.ClipY1 * Iv)));\n"
        "\t\t\t\tO.PushClip(FSlateClippingZone(FSlateRect(float(A.X), float(A.Y), float(B.X), float(B.Y))));\n"
        "\t\t\t}\n"
        "\t\t\t~FTextClip() { if (b) { O.PopClip(); } }\n"
        "\t\t};\n"
        "\t\t// p228: 名札の字（Face 1 = 細い書体）= 1 画素の暗い縁 + 影（1 画素ずらした暗い字を 1 層下に）。太い縁は細い線を呑むので 1 画素まで\n")
w = rep(w, "\t\t\tif (T.Face != 1 || T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }\n",
        "\t\t\tif (T.Face != 1 || T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }\n\t\t\tconst FTextClip Tcl(Out, G, T, Inv);\n")
w = rep(w, "\t\t\tif (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }\n\t\t\tconst float PxL = T.Px * Inv;\n",
        "\t\t\tif (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }\n\t\t\tconst FTextClip Tcl(Out, G, T, Inv);\n\t\t\tconst float PxL = T.Px * Inv;\n")
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.95f) { I = 1.f; } else if (Tj < 1.75f) { I = 1.f - (Tj - 0.95f) / 0.80f; }",
        "if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.85f) { I = 1.f; } else if (Tj < 1.30f) { I = 1.f - 0.75f * (Tj - 0.85f) / 0.45f; } else if (Tj < 1.75f) { I = 0.25f * (1.f - (Tj - 1.30f) / 0.45f); }   /* 🔴 直し 11: 見本の目に見える崩れは 0.85 秒まで → 1.3 秒で引く → 1.75 秒まで細かい粒 */")
# スキルの絵: 写しの元（絵の所）を A に分け、裂いた 5 本を足す
s = rep(s, "\t\t\t\tFXGearCCHudPlate R = P, C = P;\n\t\t\t\tR.Style = 2; R.Tex2 = NAME_None;\n",
        "\t\t\t\tFXGearCCHudPlate R = P, C = P;\n\t\t\t\tR.Style = 2; R.Tex2 = NAME_None; R.Tint = FLinearColor::White;\n")
s = rep(s, "\t\t\t\tC = R;\n\t\t\t\tR.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, 0.65f * I);\n\t\t\t\tC.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, 0.65f * I);\n\t\t\t\tAdd.Add(R); Add.Add(C);\n",
        "\t\t\t\tC = R;\n\t\t\t\tconst FXGearCCHudPlate A = R;\n"
        "\t\t\t\tR.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, 0.65f * I);\n\t\t\t\tC.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, 0.65f * I);\n\t\t\t\tAdd.Add(R); Add.Add(C);\n"
        "\t\t\t\tif (I > 0.45f)   // 🔴 直し 11: 絵を横 5 本へ裂いて別々にずらす（見本 = 形が読めないほど崩れる）+ 元の絵は暗く（材の Dim）\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tP.P3 = FMath::Max(P.P3, 0.85f * I);\n"
        "\t\t\t\t\tFRandomStream Rk(Tick * 17 + i * 3);\n"
        "\t\t\t\t\tfor (int32 s5 = 0; s5 < 5; ++s5)\n"
        "\t\t\t\t\t{\n"
        "\t\t\t\t\t\tFXGearCCHudPlate Sl = A;\n"
        "\t\t\t\t\t\tconst float B0 = float(s5) / 5.f, B1 = float(s5 + 1) / 5.f;\n"
        "\t\t\t\t\t\tSl.Pos.Y = A.Pos.Y + A.Size.Y * B0; Sl.Size.Y = A.Size.Y * (B1 - B0);\n"
        "\t\t\t\t\t\tSl.Uv = FVector4f(A.Uv.X, FMath::Lerp(A.Uv.Y, A.Uv.W, B0), A.Uv.Z, FMath::Lerp(A.Uv.Y, A.Uv.W, B1));\n"
        "\t\t\t\t\t\tif (Rk.FRand() < 0.7f) { Sl.Pos.X += Rk.FRandRange(-22.f, 22.f) * K * I; }\n"
        "\t\t\t\t\t\tSl.Tint = FLinearColor(1.f, 1.f, 1.f, 0.92f);\n"
        "\t\t\t\t\t\tAdd.Add(Sl);\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t}\n")
# 字: 横 3 本へ裂く
s = rep(s, "\t\t\tTx.Add(T);\n\t\t}\n\t\tL.Texts = MoveTemp(Tx);",
        "\t\t\tif (I > 0.45f && T.ClipY1 <= T.ClipY0)   // 🔴 直し 11: 横に 3 本の帯へ裂いて別々にずらす（見本 = 字が横の帯で切れてずれる・体力の数はずれを小さく = 読める）\n"
        "\t\t\t{\n"
        "\t\t\t\tFRandomStream Rt(Tick * 53 + int32(T.Pos.Y) * 7 + int32(T.Pos.X));\n"
        "\t\t\t\tconst float Pt = T.Px, Am = ((b == 4) ? 4.f : 16.f) * K * I;\n"
        "\t\t\t\tconst float Cut[4] = { T.Pos.Y - 2.f * Pt, T.Pos.Y + 0.43f * Pt, T.Pos.Y + 0.77f * Pt, T.Pos.Y + 3.f * Pt };\n"
        "\t\t\t\tfor (int32 c3 = 0; c3 < 3; ++c3)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tFXGearCCHudText Sl = T; Sl.ClipY0 = Cut[c3]; Sl.ClipY1 = Cut[c3 + 1];\n"
        "\t\t\t\t\tif (Rt.FRand() < 0.6f) { Sl.Pos.X += Rt.FRandRange(-Am, Am); }\n"
        "\t\t\t\t\tTx.Add(Sl);\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t\telse { Tx.Add(T); }\n"
        "\t\t}\n\t\tL.Texts = MoveTemp(Tx);")
# 粒の絵
s = rep(s, "\t\t\tFXGearCCHudPlate Dk; Dk.Pos = Mn; Dk.Size = Mx - Mn; Dk.Style = 0; Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.22f * I * Kb);   /* 🔴 直し 7: 硬い暗い箱が背景を隠した = 淡く */\n\t\t\tHudList.Plates.Insert(Dk, 0);\n\t\t}\n",
        "\t\t\tFXGearCCHudPlate Dk; Dk.Pos = Mn; Dk.Size = Mx - Mn; Dk.Style = 0; Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.22f * I * Kb);   /* 🔴 直し 7: 硬い暗い箱が背景を隠した = 淡く */\n\t\t\tHudList.Plates.Insert(Dk, 0);\n\t\t}\n"
        "\t\t{   // 🔴 直し 11: 細かい明暗の粒（見本 = 塊の上の濃い砂嵐）= 粒の絵 1 枚を 50 ms ごとに場所を変えて白と暗の 2 回（1 粒 = 2 画素）\n"
        "\t\t\tFRandomStream Rn(Tick * 29 + b * 101);\n"
        "\t\t\tconst FVector2f Sz = Mx - Mn;\n"
        "\t\t\tconst float Uw = FMath::Min(1.f, Sz.X / (1024.f * K)), Uh = FMath::Min(1.f, Sz.Y / (1024.f * K));\n"
        "\t\t\tfor (int32 nz = 0; nz < 2; ++nz)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst float U0 = Rn.FRandRange(0.f, 1.f - Uw), V0 = Rn.FRandRange(0.f, 1.f - Uh);\n"
        "\t\t\t\tFXGearCCHudPlate Nz; Nz.Pos = Mn; Nz.Size = Sz; Nz.Style = 2; Nz.Tex = FName(TEXT(\"H4MO_jam_noise\")); Nz.Uv = FVector4f(U0, V0, U0 + Uw, V0 + Uh);\n"
        "\t\t\t\tNz.Tint = (nz == 0) ? FLinearColor(0.85f, 0.92f, 1.f, 0.50f * I * Kb) : FLinearColor(0.f, 0.f, 0.02f, 0.55f * I * Kb);\n"
        "\t\t\t\tHudList.Over.Add(Nz);\n"
        "\t\t\t}\n"
        "\t\t}\n")
s = rep(s, "const int32 Ns = FMath::RoundToInt(360.f * I * Kb);", "const int32 Ns = FMath::RoundToInt(160.f * I * Kb);   /* 🔴 直し 11: 粒は絵で = 箱の粒は明るい火花だけ */")
# 危険の縁
s = rep(s, "const float A0 = Sk * (0.66f + 0.31f * Pz);", "const float A0 = Sk * (0.75f + 0.44f * Pz);   /* 🔴 直し 11: 刻みで測った = 定常 137.7 / 見本 146・山 196 / 215 */")
s = rep(s, "Sk = Sk0 * H4EaseO(Tdg / 0.47f);", "Sk = Sk0 * H4EaseO(Tdg / 0.40f);")
save(L, s)
commit()
print("OK g fix11")
