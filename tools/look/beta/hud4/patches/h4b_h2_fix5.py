# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 5（批評役 1 回目 = critic/H_round1.md・陰性対照 = 前の地図を名指し / ミニマップ 5 点・全体の地図 6 点）。
  地図の絵: コアの周りに灰色のざらついた帯（岩の絵）が残った（見本 = 道・壁・段差の線だけ）→ このパッチは全体のしきい値を 0.10 → 0.45 にしたが、
           外の道と輪の破線まで「小さな塊」として消えた（線の画素 0.9 %）= 当てた後に台本を直接直した: しきい値は 0.10 のまま・中心から 54〜86 画素の輪の内の明るい線でない画素だけ落とす（4.4 %）
  材 M_CC_UI_MapRot: 丸の中が外の枠と同じ暗さ（見本 = 一段暗い）→ 下地の色 Bg（暗い紺・不透明度 0.50）を線の下に（maprot-v2）
  ミニマップ: 縁の外向きの三角が 6 px の中抜きの線で向きが読めなかった（6 つのうち 4 つ外向きに見えない）→ 自機の矢印と同じ白い矢じり（U64）を外向きに回す /
              距離の字が印から 40〜50 px 離れてどの印の物か読めない・コアの帯に重なる → 印のすぐ内・すぐ横から試す・コアとサブ拠点の印も障害に /
              丸の縁の線が暗い（0.47 / 0.66）→ 明るく / 味方・敵 = 向きつきの矢（見本 = 小さな矢印）
  全体の地図: 直径が見本の 9 割 → 720 → 795 / 真ん中が明るい（0.155 / 0.076）→ 暗い板をもう 1 枚 / 出撃の丸を色で塗る（見本 = 赤・青の塗り）/
              場所の名前は地図の内側へ（「コア」に敵の印が重なった・「敵の出撃」が外周の線に乗った）/ 向きの扇が白い塊 → 淡い灰 / M の札 = 線の四角 / 味方・敵 = 向きつきの矢"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

ROOT = "C:/Users/佐藤　陸/prismfall/prismfall/"
# ==== 地図の絵の台本 ====
P = ROOT + "tools/look/beta/hud4/scripts/h4_map_assets.py"
t = io.open(P, encoding="utf-8").read()
a = "    line = np.clip((lum - 0.10) / 0.45, 0.0, 1.0) ** 0.8 * keep\n"
assert t.count(a) == 1
t = t.replace(a, "    # 🔴 段 H 直し 5: 明るい線だけ（0.10 では コアの周りの灰色のざらついた帯 = 岩の絵 まで残った・見本 = 道・壁・段差の線だけ）\n"
                 "    line = np.clip((lum - 0.45) / 0.30, 0.0, 1.0) ** 0.8 * keep\n")
io.open(P, "w", encoding="utf-8", newline="").write(t)
# ==== 材 ====
Q = ROOT + "tools/ue/25_import_cc_ui_parts.py"
u = io.open(Q, encoding="utf-8").read()
a = "return float4(t.rgb * Col.rgb, t.a * Col.a * m * inq);\n\"\"\"\n"
assert u.count(a) == 1
u = u.replace(a, "float la = t.a * Col.a * inq;\n"
                 "float ab = la + Bg.a * (1.0 - la);\n"
                 "float3 rgb = (t.rgb * Col.rgb * la + Bg.rgb * Bg.a * (1.0 - la)) / max(ab, 1e-4);\n"
                 "return float4(rgb, ab * m);\n\"\"\"\n")
a = "[(\"Col\", (1.0, 1.0, 1.0, 1.0)), (\"Ctr\", (0.5, 0.5, 0.0, 0.0))],\n                          [(\"Tex\", f\"{DST}/T_CC_H4MP_map_halo_b\")], \"maprot-v1\")"
assert u.count(a) == 1, u.count(a)
u = u.replace(a, "[(\"Col\", (1.0, 1.0, 1.0, 1.0)), (\"Ctr\", (0.5, 0.5, 0.0, 0.0)), (\"Bg\", (0.012, 0.016, 0.028, 0.50))],\n                          [(\"Tex\", f\"{DST}/T_CC_H4MP_map_halo_b\")], \"maprot-v2\")")
io.open(Q, "w", encoding="utf-8", newline="").write(u)

L = "XGearCCHUDLook.cpp"
s = load(L)
# ==== ミニマップ ====
s = rep(s, "\tH3Arc(Cx, Cy, Rp, 1.f, FLinearColor(0.85f, 0.92f, 1.f, 0.55f), FMath::Max(1.f, 1.4f * Kh));   // 丸の縁",
        "\tH3Arc(Cx, Cy, Rp, 1.f, FLinearColor(0.88f, 0.94f, 1.f, 0.85f), FMath::Max(1.f, 1.8f * Kh));   // 丸の縁（🔴 段 H 直し 5: 見本 = 明るい）")
s = rep(s, "\tTArray<FRim> Rims;\n", "\tTArray<FRim> Rims;\n\tTArray<FBox2f> LabBox;   // 🔴 段 H 直し 1・5: 距離の字を重ねない所（縁の印・自機・範囲の内のコアとサブ拠点・前に置いた字）\n")
s = rep(s, "\tconst float MinGap = FMath::DegreesToRadians(14.f);\n\tTArray<FBox2f> LabBox;   // 🔴 段 H 直し 1: 置いた距離の字の箱（重なったら内へずらす）\n",
        "\tconst float MinGap = FMath::DegreesToRadians(14.f);\n")
s = rep(s, "\tif (Place(FVector2D::ZeroVector, 0, CoreC, 0) && HasPart(TEXT(\"U62\"))) { const FVector2f Q = ToScr(FVector2D::ZeroVector); LIcon(Q.X, Q.Y, Sk * 1.15f, TEXT(\"U62\"), CoreC, 0.85f, 1.15f, 0.f, false); }",
        "\tif (Place(FVector2D::ZeroVector, 0, CoreC, 0) && HasPart(TEXT(\"U62\"))) { const FVector2f Q = ToScr(FVector2D::ZeroVector); LIcon(Q.X, Q.Y, Sk * 1.15f, TEXT(\"U62\"), CoreC, 0.85f, 1.15f, 0.f, false); LabBox.Add(FBox2f(Q - FVector2f(Sk * 0.62f, Sk * 0.62f), Q + FVector2f(Sk * 0.62f, Sk * 0.62f))); }")
s = rep(s, "\t\t\tconst FVector2f Q = ToScr(St.P);\n\t\t\tif (HasPart(TEXT(\"U63\"))) { LIcon(Q.X, Q.Y, Sk, TEXT(\"U63\"), C, 0.85f, 1.1f, 0.f, false); }",
        "\t\t\tconst FVector2f Q = ToScr(St.P);\n\t\t\tLabBox.Add(FBox2f(Q - FVector2f(Sk * 0.55f, Sk * 0.55f), Q + FVector2f(Sk * 0.55f, Sk * 0.55f)));\n\t\t\tif (HasPart(TEXT(\"U63\"))) { LIcon(Q.X, Q.Y, Sk, TEXT(\"U63\"), C, 0.85f, 1.1f, 0.f, false); }")
s = rep(s, "\t\tif (Place(It->MapXY(), 2, Ally, 0)) { DiaAt(ToScr(It->MapXY()), 3.2f * Sb, Ally); }",
        "\t\tif (Place(It->MapXY(), 2, Ally, 0))   // 🔴 段 H 直し 5: 見本 = 小さな矢印（向きつき）\n"
        "\t\t{\n"
        "\t\t\tconst FVector2f Qa = ToScr(It->MapXY());\n"
        "\t\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Qa.X, Qa.Y, Sk * 0.46f, TEXT(\"U64\"), Ally, 1.f, 1.1f, UE_HALF_PI - (Th + FMath::DegreesToRadians(It->MapYawDeg())), false); }\n"
        "\t\t\telse { DiaAt(Qa, 3.2f * Sb, Ally); }\n"
        "\t\t}")
s = rep(s, "\t\t\tconst float R = 3.4f * Sb;\n\t\t\tLLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f);",
        "\t\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, Sk * 0.46f, TEXT(\"U64\"), Foe, 1.f, 1.1f, UE_HALF_PI - (Th + FMath::DegreesToRadians(E->MapYawDeg())), false); }   // 🔴 段 H 直し 5: 見本 = 赤い矢印\n"
        "\t\t\telse { const float R = 3.4f * Sb; LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f); }")
s = rep(s, "\t\tH4Tri(R.P.X + R.Dir.X * (Si * 0.62f + 3.f * Kh), R.P.Y + R.Dir.Y * (Si * 0.62f + 3.f * Kh), R.Dir, (bSmall ? 4.f : 6.f) * Kh, FLinearColor(0.95f, 0.97f, 1.f, 0.95f));",
        "\t\t{   // 🔴 段 H 直し 5: 外向きの白い矢じり（自機の矢印と同じ絵 U64 を外へ回す = 前の 6 px の中抜きの三角は向きが読めなかった）\n"
        "\t\t\tconst float Ta = bSmall ? Sk * 0.30f : Sk * 0.42f, Td = Si * 0.5f + Ta * 0.45f + 2.f * Kh;\n"
        "\t\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(R.P.X + R.Dir.X * Td, R.P.Y + R.Dir.Y * Td, Ta, TEXT(\"U64\"), FLinearColor::White, 0.f, 1.25f, UE_HALF_PI + R.Ang, false); }\n"
        "\t\t\telse { H4Tri(R.P.X + R.Dir.X * (Si * 0.62f + 3.f * Kh), R.P.Y + R.Dir.Y * (Si * 0.62f + 3.f * Kh), R.Dir, (bSmall ? 4.f : 6.f) * Kh, FLinearColor(0.95f, 0.97f, 1.f, 0.95f)); }\n"
        "\t\t}")
s = rep(s, "\t\t\tconst float Din = Si * 0.95f + 10.f * Kh, Sd = Si * 0.5f + Tw * 0.5f + 6.f * Kh;\n"
           "\t\t\tconst FVector2f Cand[6] = { -R.Dir * Din, Tg * Sd, -Tg * Sd, -R.Dir * (Din + LabH * 1.2f), -R.Dir * Din + Tg * (Tw * 0.6f), -R.Dir * Din - Tg * (Tw * 0.6f) };",
        "\t\t\tconst float Din = Si * 0.5f + LabH * 0.7f + 2.f * Kh, Sd = Si * 0.5f + Tw * 0.5f + 5.f * Kh;   // 🔴 段 H 直し 5: 印のすぐ近く（前 = 40〜50 px 離れてどの印の物か読めなかった）\n"
        "\t\t\tconst FVector2f Cand[6] = { -R.Dir * Din, Tg * Sd, -Tg * Sd, -R.Dir * Din + Tg * (Tw * 0.4f), -R.Dir * Din - Tg * (Tw * 0.4f), -R.Dir * (Din + LabH * 1.3f) };")
# ==== 全体の地図 ====
s = rep(s, "Cy = H * 0.565f, Dm = 720.f * K;", "Cy = H * 0.565f, Dm = 795.f * K;   /* 🔴 段 H 直し 5: 見本の直径 = 1.1 倍 */")
s = rep(s, "\telse { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.039f, 0.055f, 0.086f, 0.60f)); }\n",
        "\telse { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.039f, 0.055f, 0.086f, 0.60f)); }\n"
        "\tLTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.004f, 0.006f, 0.012f, 0.45f));   // 🔴 段 H 直し 5: 見本 = 真ん中も暗い（丸の中の明るさの中央値 0.076 / 前 0.155）\n")
s = rep(s, "\t\tconst FVector2f Q = ToF(St.P);\n\t\tH4Text(Canvas, Q.X, Q.Y - 26.f * K, Nm, C, 18.f * K, 1);",
        "\t\tconst FVector2f Q = ToF(St.P);\n"
        "\t\t// 🔴 段 H 直し 5: 出撃の丸を色で塗る（見本 = 赤・青の塗り）・名前は地図の内側へ（見本 = 出撃は丸の上・敵の出撃は丸の下・コアは輪の上）\n"
        "\t\tif (St.Kind == TEXT(\"base\")) { const FLinearColor Cb = XGearCCCfg::Hud4TeamColor(St.Team, Mine); H3Arc(Q.X, Q.Y, 18.f * K, 1.f, FLinearColor(Cb.R, Cb.G, Cb.B, 0.55f), 36.f * K); H3Arc(Q.X, Q.Y, 36.f * K, 1.f, FLinearColor(Lift(Cb, 0.3f).R, Lift(Cb, 0.3f).G, Lift(Cb, 0.3f).B, 0.85f), FMath::Max(1.f, 1.6f * K)); }\n"
        "\t\tconst float Ly = (St.Kind == TEXT(\"base\")) ? (Q.Y < Cy ? Q.Y + 54.f * K : Q.Y - 54.f * K) : (St.Kind == TEXT(\"core\") ? Q.Y - 46.f * K : Q.Y - 26.f * K);\n"
        "\t\tH4Text(Canvas, Q.X, Ly, Nm, C, 18.f * K, 1);")
s = rep(s, "\t\tH4Img(H4LogoTeamNm(FMath::Clamp(int32(It->RoleIdx), 0, 4), true), Q.X, Q.Y, 26.f * K, 1.f);",
        "\t\tconst float Ya = FMath::DegreesToRadians(It->MapYawDeg());   // 🔴 段 H 直し 5: 見本 = 青い矢印（向きつき・前 = 6 px ほどのロゴで線に埋もれた）\n"
        "\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, 24.f * K, TEXT(\"U64\"), XGearCCCfg::TeamColor(Mine, Mine), 1.f, 1.15f, UE_HALF_PI + FMath::Atan2(-FMath::Sin(Ya) * Fl, FMath::Cos(Ya) * Fl), false); }\n"
        "\t\telse { H4Img(H4LogoTeamNm(FMath::Clamp(int32(It->RoleIdx), 0, 4), true), Q.X, Q.Y, 26.f * K, 1.f); }")
s = rep(s, "\t\t\tconst float R = 7.f * K;\n\t\t\tLLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f);",
        "\t\t\tconst float Ye = FMath::DegreesToRadians(E->MapYawDeg());   // 🔴 段 H 直し 5: 見本 = 赤い矢印\n"
        "\t\t\tif (HasPart(TEXT(\"U64\"))) { LIcon(Q.X, Q.Y, 24.f * K, TEXT(\"U64\"), Foe, 1.f, 1.15f, UE_HALF_PI + FMath::Atan2(-FMath::Sin(Ye) * Fl, FMath::Cos(Ye) * Fl), false); }\n"
        "\t\t\telse { const float R = 7.f * K; LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f); }")
s = rep(s, "FXGearCCHudPoly Pl; Pl.Col = FLinearColor(0.85f, 0.95f, 1.f, 0.16f); Pl.Th = Rf * 0.5f;",
        "FXGearCCHudPoly Pl; Pl.Col = FLinearColor(0.72f, 0.78f, 0.86f, 0.07f); Pl.Th = Rf * 0.5f;   /* 🔴 段 H 直し 5: 見本 = 薄い灰のくさび（前 = 白い塊）*/")
s = rep(s, "FLinearColor(0.85f, 0.95f, 1.f, 0.45f), 1.4f);", "FLinearColor(0.80f, 0.86f, 0.94f, 0.22f), 1.4f);")
s = rep(s, "\t\tH4Key(Xk, Ky, Kw, true);\n",
        "\t\t{   // 🔴 段 H 直し 5: 見本 = 線の四角（前 = 青い平行四辺形）\n"
        "\t\t\tconst FLinearColor Kc(0.86f, 0.90f, 0.96f, 0.85f); const float Lw = FMath::Max(1.f, 1.5f * K), X0 = Xk - Kw * 0.5f, Y0k = Ky, X1 = Xk + Kw * 0.5f, Y1k = Ky + Kw;\n"
        "\t\t\tLLine(nullptr, X0, Y0k, X1, Y0k, Kc, Lw); LLine(nullptr, X1, Y0k, X1, Y1k, Kc, Lw); LLine(nullptr, X1, Y1k, X0, Y1k, Kc, Lw); LLine(nullptr, X0, Y1k, X0, Y0k, Kc, Lw);\n"
        "\t\t}\n")
# ==== 監査役（tools/look/cc_final/net_audit_hud4b_H.md）====
s = rep(s, "\t\t\tif (!E) { continue; }\n\t\t\tconst FVector2f Q = ToScr(E->MapXY());\n\t\t\tif ((Q - FVector2f(Cx, Cy)).Size() > Rpin) { continue; }\n",
        "\t\t\tif (!E) { continue; }\n"
        "\t\t\t++NSpot;   // 🔴 段 H 直し 5（監査役 4 節）: 戻り値 = 届いた一覧の数（前の地図と同じ意味）= 丸の外も数える（[CC-TAB] の「見えている敵」を網の検査が「届いた」の証人として読む）\n"
        "\t\t\tconst FVector2f Q = ToScr(E->MapXY());\n\t\t\tif ((Q - FVector2f(Cx, Cy)).Size() > Rpin) { continue; }\n")
s = rep(s, "Q.Y - R * 0.8f, Foe, 2.f); }\n\t\t\t++NSpot;\n", "Q.Y - R * 0.8f, Foe, 2.f); }\n")
s = rep(s, "&& G->Phase == EXGearCCPhase::Playing && !Me->bDead && !GH4VicOn",
        "&& (G->Phase == EXGearCCPhase::Playing || G->Phase == EXGearCCPhase::Endgame || G->Phase == EXGearCCPhase::Overtime) && !Me->bDead && !GH4VicOn   /* 🔴 段 H 直し 5（監査役 7 節）: 終盤と延長でも開く */")
save(L, s)
commit()
print("OK h2 fix5")
