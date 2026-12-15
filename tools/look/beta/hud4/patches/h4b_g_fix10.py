# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 10（批評役 4 回目 = critic/G_round4.md・陰性対照を 4 回とも名指し）= 見本の動画を 30 fps のコマごとに測ってから直す。
  計器: 枚に HUD の時計を刻む（xgear.CCHudStamp 1・既定 0）+ 段の切り替えを同じ時計でログに出す（[CC-HUD-SEQ-RT]）。
        撮影の遅れがランごとに 0〜0.5 秒違い、4 回の批評で時刻を読み違えた（危険の縁の「短い光が無い」= 撮った瞬間が光の 0.04 秒前だった）。
  帯: 斜線は出たままでなく約 1 秒ごとの脈（右が 0.46 秒から・左は 0.10 秒後・上り 0.22・下り 0.24 秒・字が消える前に終わる）/
      位置は中心から 369 px（UE は 388 / 399 px = 外寄り）・色は灰 / 出ていく = 線は 0.09 秒保って 0.15 秒で縮み、端の丸は縮み始めの 0.06 秒で消える
  勝利: 題字と CORE CONQUEST は V 0.315〜0.348 で一気に出る（大きさは変わらない）/ 板は 0.225 から 0.06 秒で右から滑り込む /
        光の帯 = 上 0.134〜0.215・下 0.184〜0.265・長さ 1700・山が真ん中の明るさの形 / 畳み = 3.06〜3.27 で 0.27 倍・y 946 → 3.28 で札に溶ける・札は 3.21 から /
        CORE CONQUEST の字間を広く（見本の幅 314 px）/ 輪郭だけの字が出なかった原因 = 塗りの不透明度 0 の字は Slate が字ごと捨てる → 塗り 22 % を残す
  妨害: 0.02 秒で最も強く・0.95 秒保つ → 1.75 秒で消える（塊ごとの差は見本に無い）/ 体力の板も乱す（見本 = 枠・印・字が乱れて数は読める）/
        スキルの絵の写しは絵の描かれる所だけ（前 = 板の全体 = 一回り大きい残像）/ 細かい明暗の粒を増やす
  危険の縁: 0.47 秒で明るくなる・0.79 秒から 1 秒ごとに 0.30 秒の光（上り 0.13・頂 0.04・下り 0.13・×1.47）・定常を 1 割明るく /
            六角 = 全画面の網目の絵をやめ、白い輪郭 40 個を縁から 70 px の内にまばら（ゆっくり漂って明滅）
  行: 印 = 太い白の平行四辺形（字の 25 px 右）/「与えたダメージ」15 px・少し暗く / 照準の印 1.25 倍"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

# ==== 計器 ====
C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCHud4SmallEdge = 1;\n",
        "static int32 GXGearCCHudStamp = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudStamp(TEXT(\"xgear.CCHudStamp\"), GXGearCCHudStamp, TEXT(\"CC HUD4b 段 G 直し 10（計器）: 枚に HUD の時計を刻む = 左下の 26 升（白黒の見本 2 + ミリ秒の下 24 ビット）。撮った枚の本当の時刻を枚から読む（0 = 既定 = 描かない）\"));\n"
        "static int32 GXGearCCHud4SmallEdge = 1;\n")
c = rep(c, "int32 Hud4SmallEdge() { return GXGearCCHud4SmallEdge; }\n", "int32 Hud4SmallEdge() { return GXGearCCHud4SmallEdge; }\nint32 HudStamp() { return GXGearCCHudStamp; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 Hud4SmallEdge();", "\tint32 HudStamp();                   // 🔴 HUD4b 段 G 直し 10: xgear.CCHudStamp（枚に HUD の時計を刻む・既定 0）\n\tint32 Hud4SmallEdge();")
save(Hh, h)

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\treturn L;\n}\n\nint32 UXGearCCHudWidget::PaintList(",
        "\t// 🔴 HUD4b 段 G 直し 10（計器）: 枚に HUD の時計を刻む（xgear.CCHudStamp 1 のときだけ・既定 0 = 描かない）。\n"
        "\t//    撮影の遅れがランごとに違い（0〜0.5 秒）、段 G の批評で 4 回時刻を読み違えた = 枚そのものから時刻を読む。\n"
        "\t//    左下の 26 升（8 画素）: 頭の 2 つ = 白と黒の見本 / 次の 24 = GetRealTimeSeconds のミリ秒の下 24 ビット（下位から・白 = 1）。HUD の一覧の外 = 乱れ・ぼかし・閃きの上\n"
        "\tif (XGearCCCfg::HudStamp() != 0 && GetWorld())\n"
        "\t{\n"
        "\t\tconst uint32 Ms = uint32(FMath::Max(0.0, double(GetWorld()->GetRealTimeSeconds())) * 1000.0) & 0xFFFFFFu;\n"
        "\t\tconst float InvS = 1.f / FMath::Max(0.01f, G.Scale), Bs = 8.f, Yb = G.GetLocalSize().Y * G.Scale - 44.f;\n"
        "\t\tconst FSlateBrush* Wb = FCoreStyle::Get().GetBrush(\"WhiteBrush\");\n"
        "\t\t++L;\n"
        "\t\tfor (int32 i = 0; i < 26; ++i)\n"
        "\t\t{\n"
        "\t\t\tconst bool bOn = (i == 0) || (i >= 2 && ((Ms >> (i - 2)) & 1u) != 0);\n"
        "\t\t\tFSlateDrawElement::MakeBox(Out, L, G.ToPaintGeometry(FVector2f(Bs * InvS, Bs * InvS), FSlateLayoutTransform(FVector2f((4.f + Bs * float(i)) * InvS, Yb * InvS))), Wb, ESlateDrawEffect::None, bOn ? FLinearColor::White : FLinearColor::Black);\n"
        "\t\t}\n"
        "\t}\n"
        "\treturn L;\n}\n\nint32 UXGearCCHudWidget::PaintList(")
# 輪郭だけの字: 塗りの不透明度 0 = Slate が字ごと捨てる（輪郭も出ない）
w = rep(w, "Tc.A = T.Col.A * (1.f - FMath::Clamp(T.Hollow, 0.f, 1.f));",
        "Tc.A = T.Col.A * FMath::Max(0.22f, 1.f - FMath::Clamp(T.Hollow, 0.f, 1.f));   // 🔴 直し 10: 塗り 0 = Slate が不透明度 0 の字を捨てる = 輪郭も出なかった → 塗り 22 % を残す")
save(W, w)

U = "XGearCCHUD.cpp"
u = load(U)
u = ins_after(u, "TEXT(\" 🔴 無い・値が足りない cvar: %s\"), *Miss));",
              ["UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-SEQ-RT] 段 %d ｜ HUD の時計 %.3f 秒（xgear.CCHudStamp の枚と同じ時計）\"), Idx, GetWorld() ? double(GetWorld()->GetRealTimeSeconds()) : -1.0);   // 🔴 HUD4b 段 G 直し 10（計器）"])
save(U, u)

L = "XGearCCHUDLook.cpp"
s = load(L)
# ==== 帯 ====
s = rep(s, "const float Th = 0.62f + Hold, Tend = Th + 0.22f;", "const float Th = 0.62f + Hold, Tend = Th + 0.24f;")
s = rep(s, "+ FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.22f) { bGBandCur = false; }", "+ FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.24f) { bGBandCur = false; }")
s = rep(s, "\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.12f) / 0.10f);",
        "\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.09f) / 0.15f), RingK = 1.f - FMath::Clamp((T - Th - 0.09f) / 0.06f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: 見本 = 線は 0.09 秒まで全長 → 0.15 秒で縮む・端の丸は縮み始めの 0.06 秒で消える\n\t//")
s = rep(s, "\t\tif (Kx > 0.60f)\n\t\t{\n\t\t\tconst float Fr = FMath::Clamp((Kx - 0.60f) / 0.40f, 0.f, 1.f), Rn = 10.f * K;",
        "\t\tif (Kx > 0.60f && RingK > 0.f)\n\t\t{\n\t\t\tconst float Fr = FMath::Clamp((Kx - 0.60f) / 0.40f, 0.f, 1.f) * RingK, Rn = 10.f * K;")
a0 = s.index("\t// ④ 斜線（板の左右・0.48 秒から出る")
a1 = s.index("\treturn true;\n}\n\nvoid AXGearCCHUD::DrawH4Band(")
assert 0 < a1 - a0 < 3000, a1 - a0
s = s[:a0] + (
    "\t// ④ 斜線（板の左右）= 🔴 直し 10（見本を 30 fps のコマで測った）: 出たままでなく約 1 秒ごとの脈 = 右が 0.46 秒から・左は 0.10 秒後・上り 0.22・下り 0.24 秒。\n"
    "\t//    字が消える 0.40 秒前より後には始めない（見本 = 字が消える時には斜線は無い）/ 位置 = 中心から 369 px（前 = 388・399 px = 外寄り）/ 色は灰（前 = 白）\n"
    "\tfor (int32 Side = 0; Side < 2; ++Side)\n"
    "\t{\n"
    "\t\tconst float Dir = Side == 0 ? -1.f : 1.f;\n"
    "\t\tfor (int32 i = 0; i < 3; ++i)\n"
    "\t\t{\n"
    "\t\t\tfloat Pu = 0.f;\n"
    "\t\t\tfor (int32 p = 0; p < 12; ++p)\n"
    "\t\t\t{\n"
    "\t\t\t\tconst float P0 = 0.46f + 0.98f * float(p) + (Side == 0 ? 0.10f : 0.f) + 0.03f * float(i);\n"
    "\t\t\t\tif (P0 > Th - 0.40f) { break; }\n"
    "\t\t\t\tconst float Up = T - P0;\n"
    "\t\t\t\tif (Up > 0.f && Up < 0.46f) { Pu = FMath::Max(Pu, Up < 0.22f ? H4EaseO(Up / 0.22f) : 1.f - H4EaseI((Up - 0.22f) / 0.24f)); }\n"
    "\t\t\t}\n"
    "\t\t\tPu *= OutTxt;\n"
    "\t\t\tif (Pu <= 0.01f) { continue; }\n"
    "\t\t\tconst float Xs = Cx + Dir * (PwFull * 0.5f + (36.f + 18.f * float(i)) * K) - (Dir < 0.f ? 10.f * K : 9.f * K);\n"
    "\t\t\tH4Slash(Canvas, Xs, Cy - 21.f * K, 8.4f * K, 42.f * K, 17.f * K, Dir, FLinearColor(0.80f, 0.84f, 0.90f, 0.85f * Pu));\n"
    "\t\t}\n"
    "\t}\n") + s[a1:]
# ==== 勝利 ====
s = rep(s, "\t\tconst float U = (V - (i == 0 ? 0.11f : 0.165f)) / 0.08f;",
        "\t\tconst float U = (V - (i == 0 ? 0.134f : 0.184f)) / 0.081f;   // 🔴 直し 10（30 fps のコマ）: 上 = V 0.134〜0.215・下 = 0.184〜0.265・長さ 1700（半値の幅 840）・山 +122\n\t\t//")
s = rep(s, "\t\t\tconst float Bw = 1300.f * K, Xa = FMath::Lerp(W, -Bw, U), Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K;\n"
           "\t\t\tLTile(Canvas, Xa, Ya, Bw, Hb, FLinearColor(0.85f, 0.90f, 1.f, 0.30f));\n"
           "\t\t\tLTex(Xa - 80.f * K, Ya, Bw + 160.f * K, Hb, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.55f));\n",
        "\t\t\tconst float Bl = 1700.f * K, Xc = FMath::Lerp(W + Bl * 0.5f, -Bl * 0.5f, U), Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K;\n"
        "\t\t\tfor (int32 sl = 0; sl < 17; ++sl) { const float U0 = float(sl) / 17.f, Um = (float(sl) + 0.5f) / 17.f, Ab = 0.28f * FMath::Square(FMath::Sin(Um * UE_PI)); LTile(Canvas, Xc - Bl * 0.5f + Bl * U0, Ya, Bl / 17.f + 1.f, Hb, FLinearColor(0.88f, 0.92f, 1.f, Ab)); }\n")
s = rep(s, "\tconst float Fd = FMath::Clamp((V - 3.05f) / 0.20f, 0.f, 1.f);",
        "\tconst float Fd = FMath::Clamp((V - 3.06f) / 0.21f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: V 3.065 = 1 倍・3.132 = 0.71 倍 y 610・3.198 = 0.47 倍 y 794・3.265 = 0.27 倍 y 946 → 3.28 で札に溶ける\n\t//")
s = rep(s, "\tconst float Bs = 1.f - 0.60f * Fd, BCy = FMath::Lerp(372.f, 864.f, Fd) * K, BA = 1.f - FMath::Clamp((V - 3.25f) / 0.06f, 0.f, 1.f);",
        "\tconst float Bs = 1.f - 0.73f * Fd, BCy = (372.f + 574.f * (1.f - FMath::Pow(1.f - Fd, 1.4f))) * K, BA = 1.f - FMath::Clamp((V - 3.265f) / 0.03f, 0.f, 1.f);")
s = rep(s, "const float Kp = H4EaseO((V - 0.20f) / 0.12f);", "const float Kp = H4EaseO((V - 0.225f) / 0.06f);   /* 🔴 直し 10: 見本 = V 0.215 は無い・0.248 は右へ約 100 px・0.282 で止まる */")
s = rep(s, "const float Sc = 0.55f * K * Bs, Dx = (1.f - Kp) * 300.f * K;", "const float Sc = 0.55f * K * Bs, Dx = (1.f - Kp) * 400.f * K;")
s = rep(s, "const float Kt = H4EaseO((V - 0.27f) / 0.12f);", "const float Kt = FMath::Clamp((V - 0.315f) / 0.033f, 0.f, 1.f);   // 🔴 直し 10（30 fps のコマ）: 見本 = V 0.315 は無い → 0.348 で題字も CORE CONQUEST も一気に全部")
s = rep(s, "const float Ts = (1.12f - 0.12f * Kt) * Bs;", "const float Ts = Bs;   // 🔴 直し 10: 見本 = 入りで大きさは変わらない")
s = rep(s, "\t\t\tFTrack Tk(0.35f);\n\t\t\tGTextHollow", "\t\t\tFTrack Tk(0.50f);   // 🔴 直し 10: 見本 = 字間が広い（幅 314 px / UE 258 px）\n\t\t\tGTextHollow")
s = rep(s, "const float Kb = H4EaseO((V - 3.15f) / 0.12f);", "const float Kb = H4EaseO((V - 3.21f) / 0.06f);   // 🔴 直し 10（30 fps のコマ）: 見本 = 3.232 で出始め 3.265 でほぼ全部（直し 8 の 3.15 は早い）")
# ==== 妨害 ====
s = rep(s, "if (Tj < 0.05f) { I = Tj / 0.05f; } else if (Tj < 0.8f) { I = 1.f; } else if (Tj < 1.9f) { I = 1.f - (Tj - 0.8f) / 1.1f; }",
        "if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.95f) { I = 1.f; } else if (Tj < 1.75f) { I = 1.f - (Tj - 0.95f) / 0.80f; }   /* 🔴 直し 10（30 fps のコマ・塊ごと）: 0.02 秒で最も強く・0.95 秒保つ → 1.75 秒で消える（塊ごとの差は無い）*/")
s = rep(s, "if (bStill && Tj >= 1.9f) {", "if (bStill && Tj >= 1.75f) {")
s = rep(s, "(bStill || Tj < 2.4f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 1.9f) / 0.5f, 0.f, 1.f)) : 0.f;",
        "(bStill || Tj < 2.25f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 1.75f) / 0.5f, 0.f, 1.f)) : 0.f;")
s = rep(s, "if (!bStill && Tj > 2.5f) { GJamT0 = -99.f; }", "if (!bStill && Tj > 2.3f) { GJamT0 = -99.f; }")
s = rep(s, "if (P.Style == 5 && !P.Tex.IsNone() && b != 4 && I > 0.25f)", "if (P.Style == 5 && !P.Tex.IsNone() && I > 0.25f)")
s = rep(s, "\t\t\t\tR.Style = 2; C.Style = 2; R.Uv = FVector4f(0.f, 0.f, 1.f, 1.f); C.Uv = R.Uv;\n",
        "\t\t\t\tR.Style = 2; R.Tex2 = NAME_None;\n"
        "\t\t\t\t{   // 🔴 直し 10: 写しは絵の描かれる所（枠の穴 × 絵の寄せ ArtZoom 1.18）だけ = 前は板の全体へ伸ばした = 一回り大きい残像になった\n"
        "\t\t\t\t\tconst float Pad = (P.Fill > 0.f && !P.Tex2.IsNone()) ? P.Fill : 1.22f, Az = 1.18f;\n"
        "\t\t\t\t\tconst FVector4f Hb = P.Tex2.IsNone() ? FVector4f(0.1171875f, 0.125f, 0.8828125f, 0.87109375f) : P.Margin;\n"
        "\t\t\t\t\tconst float Hs = FMath::Max(0.01f, FMath::Max(Hb.Z - Hb.X, Hb.W - Hb.Y));\n"
        "\t\t\t\t\tconst float Fx0 = 0.5f + (Hb.X - 0.5f) / Pad, Fy0 = 0.5f + (Hb.Y - 0.5f) / Pad, Fx1 = 0.5f + (Hb.Z - 0.5f) / Pad, Fy1 = 0.5f + (Hb.W - 0.5f) / Pad;\n"
        "\t\t\t\t\tconst float Ux = (Hb.Z - Hb.X) / Hs / (2.f * Az), Uy = (Hb.W - Hb.Y) / Hs / (2.f * Az);\n"
        "\t\t\t\t\tR.Pos = FVector2f(P.Pos.X + P.Size.X * Fx0, P.Pos.Y + P.Size.Y * Fy0); R.Size = FVector2f(P.Size.X * (Fx1 - Fx0), P.Size.Y * (Fy1 - Fy0));\n"
        "\t\t\t\t\tR.Uv = FVector4f(0.5f - Ux, 0.5f - Uy, 0.5f + Ux, 0.5f + Uy);\n"
        "\t\t\t\t}\n"
        "\t\t\t\tC = R;\n")
s = rep(s, "if ((P.Style == 2 || P.Style == 3 || P.Style == 4) && b != 4 && I > 0.25f)", "if ((P.Style == 2 || P.Style == 3 || P.Style == 4) && I > 0.25f)   /* 🔴 直し 10: 体力の板も（見本 = 枠・印・字が乱れて数は読める）*/")
s = rep(s, "\t\t\t\tFXGearCCHudPlate R = P, C = P;\n\t\t\t\tR.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.70f * I);\n\t\t\t\tC.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.70f * I);\n",
        "\t\t\t\tFXGearCCHudPlate R = P, C = P;\n\t\t\t\tconst float Ob = (b == 4) ? Os * 0.6f : Os;\n\t\t\t\tR.Pos.X -= Ob; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.70f * I);\n\t\t\t\tC.Pos.X += Ob; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.70f * I);\n")
s = rep(s, "\t\t\tif (b != 4 && I > 0.25f)\n\t\t\t{\n\t\t\t\tFXGearCCHudText R = T, C = T;\n\t\t\t\tR.Pos.X -= Os * 0.8f; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * 0.75f * I);\n\t\t\t\tC.Pos.X += Os * 0.8f; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * 0.75f * I);\n",
        "\t\t\tif (I > 0.25f)   // 🔴 直し 10: 体力の板の字も（ずれと濃さは半分 = 数は読める）\n\t\t\t{\n\t\t\t\tFXGearCCHudText R = T, C = T;\n\t\t\t\tconst float Ot = (b == 4) ? 0.45f : 0.8f, At = (b == 4) ? 0.45f : 0.75f;\n"
        "\t\t\t\tR.Pos.X -= Os * Ot; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * At * I);\n\t\t\t\tC.Pos.X += Os * Ot; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * At * I);\n")
s = rep(s, "\t\t\tif (b != 4 && I > 0.25f)\n\t\t\t{\n\t\t\t\tFXGearCCHudLine R = Ln, C = Ln;\n\t\t\t\tR.A.X -= Os; R.B.X -= Os;",
        "\t\t\tif (I > 0.25f)\n\t\t\t{\n\t\t\t\tFXGearCCHudLine R = Ln, C = Ln;\n\t\t\t\tconst float Ol = (b == 4) ? Os * 0.6f : Os;\n\t\t\t\tR.A.X -= Ol; R.B.X -= Ol;")
s = rep(s, "C.A.X += Os; C.B.X += Os;", "C.A.X += Ol; C.B.X += Ol;")
s = rep(s, "\t\tconst float Kb = (b == 4) ? 0.45f : 1.f;\n\t\tconst FVector2f Mn = Bx[b].Min, Mx = Bx[b].Max;", "\t\tconst float Kb = (b == 4) ? 0.65f : 1.f;   // 🔴 直し 10: 体力の板も見本と同じくらい\n\t\tconst FVector2f Mn = Bx[b].Min, Mx = Bx[b].Max;")
s = rep(s, "const int32 Ns = FMath::RoundToInt(160.f * I * Kb);", "const int32 Ns = FMath::RoundToInt(360.f * I * Kb);   /* 🔴 直し 10: 見本 = 細かい明暗の粒 */")
s = rep(s, "\t\t\tP.Tint = FLinearColor(0.85f, 0.92f, 1.f, Rs.FRandRange(0.35f, 0.8f) * I * Kb);\n",
        "\t\t\tP.Tint = (k % 5 < 2) ? FLinearColor(0.f, 0.f, 0.02f, Rs.FRandRange(0.4f, 0.85f) * I * Kb) : FLinearColor(0.85f, 0.92f, 1.f, Rs.FRandRange(0.35f, 0.8f) * I * Kb);\n")
# ==== 危険の縁 ====
s = rep(s, "\t\tconst float Sk = 0.75f + 0.25f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);", "\t\tconst float Sk0 = 0.75f + 0.25f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);")
s = rep(s, "\t\tconst float Tdg = (Now - GDangerT0) / Sl, Ph = FMath::Fmod(FMath::Max(0.f, Tdg - 0.8f), 1.f);\n",
        "\t\tconst float Tdg = (Now - GDangerT0) / Sl, Ph = FMath::Fmod(FMath::Max(0.f, Tdg - 0.79f), 1.f);\n")
s = rep(s, "\t\tconst float Pulse = (Tdg < 0.8f) ? 0.f : (Ph < 0.08f ? Ph / 0.08f : FMath::Max(0.f, 1.f - (Ph - 0.08f) / 0.14f));",
        "\t\tconst float Pulse = (Tdg < 0.79f) ? 0.f : (Ph < 0.13f ? H4EaseIO(Ph / 0.13f) : (Ph < 0.17f ? 1.f : 1.f - H4EaseIO(FMath::Clamp((Ph - 0.17f) / 0.13f, 0.f, 1.f))));   // 🔴 直し 10（30 fps のコマ）: 見本 = 0.79 秒から 1 秒ごとに上り 0.13・頂 0.04・下り 0.13 秒\n\t\t//")
s = rep(s, "\t\tconst float Pz = Pulse;\n", "\t\tconst float Pz = Pulse, Sk = Sk0 * H4EaseO(Tdg / 0.47f);   // 🔴 直し 10: 見本 = 始まりから 0.47 秒で明るくなる\n")
s = rep(s, "const float A0 = Sk * (0.59f + 0.23f * Pz);", "const float A0 = Sk * (0.66f + 0.31f * Pz);   // 🔴 直し 10: 見本 = 定常 146（UE 131 = 1 割暗い）・光の山 ×1.47")
s = rep(s, "\t\tLTex(0.f, 0.f, W, H, TEXT(\"H4MO_danger_hex\"), FLinearColor(1.f, 1.f, 1.f, Sk * (0.40f + 0.15f * Pulse)));",
        "\t\t{   // 🔴 直し 10（見本をコマで見た）: 六角 = 14〜40 px の白い輪郭 40 個を縁から 70 px の内にまばら・ゆっくり漂って明滅（前 = 全画面の網目の絵 H4MO_danger_hex）\n"
        "\t\t\tFRandomStream Hr(424242);\n"
        "\t\t\tconst float Th2 = FMath::Max(1.f, 1.8f * K), Tn = Now / Sl;\n"
        "\t\t\tfor (int32 hx = 0; hx < 40; ++hx)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst int32 Ed = (hx < 14) ? 0 : (hx < 28) ? 1 : (hx < 34) ? 2 : 3;   // 左・右・上・下\n"
        "\t\t\t\tconst float R = Hr.FRandRange(7.f, 20.f) * K, In = Hr.FRandRange(4.f, 66.f) * K, Al = Hr.FRandRange(0.f, 1.f), Ph1 = Hr.FRandRange(0.f, 6.28f), Sp = Hr.FRandRange(1.2f, 2.6f), Dr = Hr.FRandRange(0.6f, 1.4f);\n"
        "\t\t\t\tfloat X = (Ed == 0) ? In : (Ed == 1) ? W - In : FMath::Lerp(120.f * K, W - 120.f * K, Al);\n"
        "\t\t\t\tfloat Y = (Ed <= 1) ? FMath::Lerp(150.f * K, H - 150.f * K, Al) : (Ed == 2 ? In * 0.8f : H - In * 0.8f);\n"
        "\t\t\t\tX += FMath::Sin(Tn * 0.35f * Dr + Ph1) * 6.f * K; Y += FMath::Cos(Tn * 0.28f * Dr + Ph1) * 6.f * K;\n"
        "\t\t\t\tconst float Ah = Sk * FMath::Clamp(0.55f + 0.45f * FMath::Sin(Tn * Sp + Ph1), 0.f, 1.f) * (0.70f + 0.30f * Pz);\n"
        "\t\t\t\tif (Ah < 0.02f) { continue; }\n"
        "\t\t\t\tFXGearCCHudPoly Po; Po.Col = FLinearColor(0.92f, 0.95f, 1.f, Ah); Po.Th = Th2;\n"
        "\t\t\t\tfor (int32 v = 0; v <= 6; ++v) { const float An = UE_PI / 3.f * float(v); Po.Pts.Add(FVector2f(X + R * FMath::Cos(An), Y + R * 0.92f * FMath::Sin(An))); }\n"
        "\t\t\t\tGL->Polys.Add(MoveTemp(Po));\n"
        "\t\t\t}\n"
        "\t\t}")
s = rep(s, "\t\tif (Ph < 0.35f)\n\t\t{\n\t\t\tconst float Ba = (1.f - Ph / 0.35f) * Sk;", "\t\tif (Tdg >= 0.79f && Ph < 0.35f)   // 🔴 直し 10: 最初の光の前は出さない\n\t\t{\n\t\t\tconst float Ba = (1.f - Ph / 0.35f) * Sk;")
# ==== 行・ダメージの板 ====
s = rep(s, "H4Slash(Canvas, X1 - 20.f * K, Y0 + Rh * 0.5f - 15.f * K, 4.f * K, 22.f * K, 8.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));",
        "H4Slash(Canvas, X1 - 48.f * K, Y0 + Rh * 0.5f - 14.f * K, 11.f * K, 20.f * K, 10.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));   /* 🔴 直し 10: 見本 = 太い白の平行四辺形・字の 25 px 右 */")
s = rep(s, "TEXT(\"与えたダメージ\"), FLinearColor(0.85f, 0.88f, 0.93f, 0.95f), 17.f * K, 0, 0.77f);", "TEXT(\"与えたダメージ\"), FLinearColor(0.74f, 0.78f, 0.85f, 0.95f), 15.f * K, 0, 0.68f);   /* 🔴 直し 10: 見本 = 14 % 細く少し暗い */")
s = rep(s, "Iy = Y0 + 94.f * Sc + 1.f * K, Lw2 = FMath::Max(1.f, 1.6f * K);", "Iy = Y0 + 94.f * Sc + 1.f * K, Lw2 = FMath::Max(1.f, 1.8f * K);   // 🔴 直し 10: 見本 = 1.25 倍")
s = rep(s, "\t\t\tH3Arc(Ix, Iy, 5.5f * K, 1.f, Ic, Lw2);\n\t\t\tLLine(nullptr, Ix - 10.5f * K, Iy, Ix - 3.5f * K, Iy, Ic, Lw2); LLine(nullptr, Ix + 3.5f * K, Iy, Ix + 10.5f * K, Iy, Ic, Lw2);\n\t\t\tLLine(nullptr, Ix, Iy - 10.5f * K, Ix, Iy - 3.5f * K, Ic, Lw2); LLine(nullptr, Ix, Iy + 3.5f * K, Ix, Iy + 10.5f * K, Ic, Lw2);",
        "\t\t\tH3Arc(Ix, Iy, 6.9f * K, 1.f, Ic, Lw2);\n\t\t\tLLine(nullptr, Ix - 13.1f * K, Iy, Ix - 4.4f * K, Iy, Ic, Lw2); LLine(nullptr, Ix + 4.4f * K, Iy, Ix + 13.1f * K, Iy, Ic, Lw2);\n\t\t\tLLine(nullptr, Ix, Iy - 13.1f * K, Ix, Iy - 4.4f * K, Ic, Lw2); LLine(nullptr, Ix, Iy + 4.4f * K, Ix, Iy + 13.1f * K, Ic, Lw2);")
save(L, s)
commit()
print("OK g fix10")
