# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 7（批評役 2 回目 = critic/H_round2.md・陰性対照を名指し / ミニマップ 6・全体の地図 7・縮尺の比べ（新）7）。
  ミニマップ: 縁の矢じりが水色（見本 = 白）・自機と味方が同じ矢じりで色でしか見分けられない → 縁の矢じりと自機の矢印を白へ塗る（味方は青のまま）/
              地図の線が明るい（縁の丸の 5〜8 割 / 見本 3〜5 割）・丸の中が明るい紺（見本 ≒ 黒）・赤い光が透けて丸の中が 3 倍明るくなった →
              線 0.60 → 0.45・下地 0.50 → 0.78（材の下地の色を板から渡す = 作り直し不要）/ 自機の前の薄い扇が無い → 足す /
              コアの横の読めない小さな字形（「C」と点）= 地図の絵の帯の中の小さな輪 → 絵から落とす（中心から 58〜82 画素は全部）
  全体の地図: 向きの扇が自機から離れた白い塊 → 自機から伸びる直線の縁の扇（細い放射の線）/ 出撃の丸が光る玉 → 平たい半透明と細い縁 /
              「コア」「中州」「西の門」に線や印が重なる → 名前の下に暗い地・門の名前は内側へ / 下の一行が 15〜20 % 大きい・M の札が正方形 → 15 px・横長"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

ROOT = "C:/Users/佐藤　陸/prismfall/prismfall/"
P = ROOT + "tools/look/beta/hud4/scripts/h4_map_assets.py"
t = io.open(P, encoding="utf-8").read()
a = "    line[(rp >= 54) & (rp <= 86) & (lum < 0.75)] = 0.0\n"
assert t.count(a) == 1
t = t.replace(a, a + "    line[(rp >= 58) & (rp <= 82)] = 0.0   # 🔴 段 H 直し 7: 帯の中の小さな輪（ミニマップで読めない字形「C」に見えた）= 内外の輪（54・86 画素）だけ残す\n")
io.open(P, "w", encoding="utf-8", newline="").write(t)

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Ctr\"), FLinearColor(P.V2.X, P.V2.Y, 0.f, 0.f));\n\t\t\t\tM->SetVectorParameterValue(TEXT(\"Col\"), P.Tint);\n",
        "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Ctr\"), FLinearColor(P.V2.X, P.V2.Y, 0.f, 0.f));\n\t\t\t\tM->SetVectorParameterValue(TEXT(\"Col\"), P.Tint);\n"
        "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Bg\"), P.EdgeCol.A > 0.f ? P.EdgeCol : FLinearColor(0.012f, 0.016f, 0.028f, 0.50f));   // 🔴 HUD4b 段 H 直し 7: 丸の中の下地（板の EdgeCol）\n")
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
# ==== ミニマップ ====
s = rep(s, "\tPm.Tint = FLinearColor(0.82f, 0.88f, 0.98f, 0.60f);",
        "\tPm.Tint = FLinearColor(0.82f, 0.88f, 0.98f, 0.45f); Pm.EdgeCol = FLinearColor(0.008f, 0.011f, 0.020f, 0.78f);   // 🔴 段 H 直し 7: 見本 = 線は縁の 3〜5 割・丸の中は ≒ 黒（赤い光が透けた）")
s = rep(s, "LIcon(R.P.X + R.Dir.X * Td, R.P.Y + R.Dir.Y * Td, Ta, TEXT(\"U64\"), FLinearColor::White, 0.f, 1.25f, UE_HALF_PI + R.Ang, false);",
        "LIcon(R.P.X + R.Dir.X * Td, R.P.Y + R.Dir.Y * Td, Ta, TEXT(\"U64\"), FLinearColor::White, 1.f, 1.25f, UE_HALF_PI + R.Ang, false);   /* 🔴 直し 7: 白へ塗る（見本 = 白い矢じり）*/")
s = rep(s, "\tif (HasPart(TEXT(\"U64\"))) { LIcon(Cx, OwnY, Sk * 0.85f, TEXT(\"U64\"), FLinearColor::White, 0.f, 1.3f, 0.f, true); }",
        "\t{   // 🔴 段 H 直し 7: 自機の前の薄い扇（見本）= 自機から上へ細い放射の線\n"
        "\t\tconst float Rf = Sk * 2.3f, Half = FMath::DegreesToRadians(28.f);\n"
        "\t\tfor (int32 i = 0; i <= 18; ++i) { const float An = -UE_HALF_PI - Half + 2.f * Half * float(i) / 18.f; LLine(nullptr, Cx, OwnY, Cx + FMath::Cos(An) * Rf, OwnY + FMath::Sin(An) * Rf, FLinearColor(0.78f, 0.85f, 0.94f, (i == 0 || i == 18) ? 0.22f : 0.05f), FMath::Max(1.f, (i == 0 || i == 18) ? 1.f : 3.f * Kh)); }\n"
        "\t}\n"
        "\tif (HasPart(TEXT(\"U64\"))) { LIcon(Cx, OwnY, Sk * 0.85f, TEXT(\"U64\"), FLinearColor::White, 1.f, 1.3f, 0.f, true); }   // 🔴 直し 7: 白へ塗る（味方の青い矢と見分ける）")
# ==== 全体の地図 ====
s = rep(s, "H3Arc(Q.X, Q.Y, 18.f * K, 1.f, FLinearColor(Cb.R, Cb.G, Cb.B, 0.55f), 36.f * K); H3Arc(Q.X, Q.Y, 36.f * K, 1.f, FLinearColor(Lift(Cb, 0.3f).R, Lift(Cb, 0.3f).G, Lift(Cb, 0.3f).B, 0.85f), FMath::Max(1.f, 1.6f * K));",
        "H3Arc(Q.X, Q.Y, 18.f * K, 1.f, FLinearColor(Cb.R, Cb.G, Cb.B, 0.30f), 36.f * K); H3Arc(Q.X, Q.Y, 36.f * K, 1.f, FLinearColor(Lift(Cb, 0.3f).R, Lift(Cb, 0.3f).G, Lift(Cb, 0.3f).B, 0.60f), FMath::Max(1.f, 1.2f * K));   /* 🔴 直し 7: 平たい半透明と細い縁（前 = 光る玉）*/")
s = rep(s, "\t\tH4Text(Canvas, Q.X, Ly, Nm, C, 18.f * K, 1);",
        "\t\tconst float Lx = (St.Kind == TEXT(\"gate\")) ? Q.X + (Q.X < Cx ? 48.f * K : -48.f * K) : Q.X, Ly2 = (St.Kind == TEXT(\"gate\")) ? Q.Y : Ly;   // 🔴 段 H 直し 7: 門の名前は内側へ（外の輪の線が字を貫いた）\n"
        "\t\t{ const float Tw2 = H3TextW(Canvas, Nm, 18.f * K); LTile(Canvas, Lx - Tw2 * 0.5f - 5.f * K, Ly2 - 14.f * K, Tw2 + 10.f * K, 26.f * K, FLinearColor(0.006f, 0.009f, 0.016f, 0.62f)); }   // 名前の下に暗い地（線や印が字に重ならない）\n"
        "\t\tH4Text(Canvas, Lx, Ly2, Nm, C, 18.f * K, 1);")
a0 = s.index("\t\tfor (int32 i = 0; i < 12; ++i)   // 向きの扇（中は薄く・縁を少し明るく）\n")
a1 = s.index("\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, 30.f * K, TEXT(\"U64\"), FLinearColor::White, 0.f, 1.3f, UE_HALF_PI + A0, true); }")
assert 0 < a1 - a0 < 2000, a1 - a0
s = s[:a0] + (
    "\t\t// 🔴 段 H 直し 7: 向きの扇 = 自機から伸びる直線の縁の扇（見本）= 細い放射の線 + 縁の 2 本 + 弧（前 = 自機から離れた白い塊）\n"
    "\t\tfor (int32 i = 0; i <= 24; ++i)\n"
    "\t\t{\n"
    "\t\t\tconst float Aa = A0 - Half + 2.f * Half * float(i) / 24.f, Ab = A0 - Half + 2.f * Half * float(FMath::Min(i + 1, 24)) / 24.f;\n"
    "\t\t\tconst bool bEdge = (i == 0 || i == 24);\n"
    "\t\t\tLLine(nullptr, Q.X, Q.Y, Q.X + FMath::Cos(Aa) * Rf, Q.Y + FMath::Sin(Aa) * Rf, FLinearColor(0.74f, 0.80f, 0.88f, bEdge ? 0.30f : 0.05f), bEdge ? FMath::Max(1.f, 1.2f * K) : FMath::Max(1.f, 3.5f * K));\n"
    "\t\t\tif (i < 24) { LLine(nullptr, Q.X + FMath::Cos(Aa) * Rf, Q.Y + FMath::Sin(Aa) * Rf, Q.X + FMath::Cos(Ab) * Rf, Q.Y + FMath::Sin(Ab) * Rf, FLinearColor(0.80f, 0.86f, 0.94f, 0.22f), 1.2f); }\n"
    "\t\t}\n"
    "\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, 30.f * K, TEXT(\"U64\"), FLinearColor::White, 1.f, 1.3f, UE_HALF_PI + A0, true); }   // 🔴 直し 7: 白へ塗る（味方の青い矢と見分ける）") + s[a1 + len("\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, 30.f * K, TEXT(\"U64\"), FLinearColor::White, 0.f, 1.3f, UE_HALF_PI + A0, true); }"):]
s = rep(s, "const FLinearColor Kc(0.86f, 0.90f, 0.96f, 0.85f); const float Lw = FMath::Max(1.f, 1.5f * K), X0 = Xk - Kw * 0.5f, Y0k = Ky, X1 = Xk + Kw * 0.5f, Y1k = Ky + Kw;",
        "const FLinearColor Kc(0.86f, 0.90f, 0.96f, 0.85f); const float Lw = FMath::Max(1.f, 1.5f * K), X0 = Xk - Kw * 0.62f, Y0k = Ky + Kw * 0.08f, X1 = Xk + Kw * 0.62f, Y1k = Ky + Kw * 0.92f;   /* 🔴 直し 7: 見本 = 横長 */")
s = rep(s, "\t\tH4Text(Canvas, Xk + Kw * 0.95f, Ky + Kw * 0.5f, TEXT(\"押している間 全体の地図 ・ 移動はできる\"), FLinearColor(0.80f, 0.85f, 0.92f, 0.95f), 17.f * K, 0);",
        "\t\tH4Text(Canvas, Xk + Kw * 1.0f, Ky + Kw * 0.5f, TEXT(\"押している間 全体の地図 ・ 移動はできる\"), FLinearColor(0.80f, 0.85f, 0.92f, 0.95f), 15.f * K, 0, 0.70f);   /* 🔴 直し 7: 見本 = 15〜20 % 小さい */")
save(L, s)
commit()
print("OK h2 fix7")
