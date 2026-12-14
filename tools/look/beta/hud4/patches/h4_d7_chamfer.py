# -*- coding: utf-8 -*-
"""HUD4 段 D の直し 5（比べの画 D2・D3 で見つけた）:
   1. 板の形 = 見本は左上と右下の角を 45° に落とした HUD4 の板（layout.json の「角 10・14・16・18」= 落とす長さ）→ 前は角の丸い箱
      → 縁 = 角を落とした閉じた折れ線 / 中 = 角の小さい箱（角の外の小さい三角は暗い下地に沈む）
   2. 軌道 = 点を Catmull-Rom で 4 つに割って滑らかに（見本の場面の線は点が少なく角ばった・実キーの線も滑らかになる）
   3. 軌道の上のロールの印 = 見本はひし形の枠の中に印 → 枠の線（半径 14）を足した"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(PX(X), PY(Y)); P.Size = FVector2f(Wd * K, Hd * K); P.Style = 6; P.Ghost = 1.f; P.Chamfer = Rad * K;\n"
           "\t\tP.Tint = A(Fill, 1.f); P.EdgeCol = A(Edge, 1.f); P.EdgeW = EdgeW * K;\n"
           "\t\tGL->Plates.Add(P);\n",
        "\t\t// 🔴 段 D 直し 5: 見本の HUD4 の板 = 左上と右下の角を 45° に落とす（Rad = 落とす長さ）。中 = 角の小さい箱 / 縁 = 角を落とした閉じた折れ線\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(PX(X), PY(Y)); P.Size = FVector2f(Wd * K, Hd * K); P.Style = 6; P.Ghost = 1.f; P.Chamfer = 2.f * K;\n"
        "\t\tP.Tint = A(Fill, 1.f); P.EdgeCol = FLinearColor(0.f, 0.f, 0.f, 0.f); P.EdgeW = 1.f;\n"
        "\t\tGL->Plates.Add(P);\n"
        "\t\tconst float C = FMath::Min(Rad, FMath::Min(Wd, Hd) * 0.45f);\n"
        "\t\tFXGearCCHudPoly Po; Po.Col = A(Edge, 1.f); Po.Th = EdgeW * K;\n"
        "\t\tPo.Pts = { FVector2f(PX(X + C), PY(Y)), FVector2f(PX(X + Wd), PY(Y)), FVector2f(PX(X + Wd), PY(Y + Hd - C)), FVector2f(PX(X + Wd - C), PY(Y + Hd)),\n"
        "\t\t           FVector2f(PX(X), PY(Y + Hd)), FVector2f(PX(X), PY(Y + C)), FVector2f(PX(X + C), PY(Y)) };\n"
        "\t\tGL->Polys.Add(Po);\n")
s = rep(s, "\t\tTArray<FVector2f> Sp;\n\t\tfor (const FVector2f& U : L.Pts) { Sp.Add(UV(U)); }\n",
        "\t\tTArray<FVector2f> Sp;\n"
        "\t\t{\n"
        "\t\t\t// 🔴 段 D 直し 5: Catmull-Rom で 4 つに割る（線を滑らかに・端は端の点を繰り返す）\n"
        "\t\t\tTArray<FVector2f> Raw;\n"
        "\t\t\tfor (const FVector2f& U : L.Pts) { Raw.Add(UV(U)); }\n"
        "\t\t\tconst int32 Nr = Raw.Num();\n"
        "\t\t\tfor (int32 i = 0; i + 1 < Nr; ++i)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst FVector2f P0 = Raw[FMath::Max(0, i - 1)], P1 = Raw[i], P2 = Raw[i + 1], P3 = Raw[FMath::Min(Nr - 1, i + 2)];\n"
        "\t\t\t\tfor (int32 k = 0; k < 4; ++k)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst float t = float(k) / 4.f, t2 = t * t, t3 = t2 * t;\n"
        "\t\t\t\t\tSp.Add(0.5f * ((2.f * P1) + (P2 - P0) * t + (2.f * P0 - 5.f * P1 + 4.f * P2 - P3) * t2 + (3.f * P1 - P0 - 3.f * P2 + P3) * t3));\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t\tif (Nr > 0) { Sp.Add(Raw.Last()); }\n"
        "\t\t}\n")
s = rep(s, "H4Img(H4LogoTeamNm(L.Role, bBlue), Q.X, Q.Y, 28.f * K, Ka); break; }",
        "H4Img(H4LogoTeamNm(L.Role, bBlue), Q.X, Q.Y, 22.f * K, Ka); { const float Rq = 14.f * K; FXGearCCHudPoly Dq; Dq.Col = A(CMl, 1.f); Dq.Th = 1.4f * K; Dq.Pts = { FVector2f(Q.X, Q.Y - Rq), FVector2f(Q.X + Rq, Q.Y), FVector2f(Q.X, Q.Y + Rq), FVector2f(Q.X - Rq, Q.Y), FVector2f(Q.X, Q.Y - Rq) }; GL->Polys.Add(Dq); } break; }")
# 4. 盤面の上の物の重なり = 一覧は「板 → 折れ線 → 線 → 線の上の板（Over）→ 字」の順 = 板で描いたステッカー・ポインター・矢印・印が軌道（折れ線）の下に沈んだ
#    → 線の上の板（Over）へ（見本 = ステッカーとポインターは線の上）。印の中 = 暗い丸（線の上・枠の内）
s = rep(s, "\t\tLTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT(\"H4MC_hex_fill\"), A(FLinearColor(0.039f, 0.055f, 0.086f, 0.82f), 1.f));\n"
           "\t\tLTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT(\"H4MC_hex_line\"), A(CMl, 1.f));\n"
           "\t\tH4Img(FName(SkNm[FMath::Clamp(Sk.Kind, 0, 7)]), P.X, P.Y, R * 2.f * 0.92f, Ka);\n",
        "\t\tLTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT(\"H4MC_hex_fill\"), A(FLinearColor(0.039f, 0.055f, 0.086f, 0.82f), 1.f), 0.f, true);   // 線の上（Over）\n"
        "\t\tLTex(P.X - R, P.Y - R, R * 2.f, R * 2.f, TEXT(\"H4MC_hex_line\"), A(CMl, 1.f), 0.f, true);\n"
        "\t\tH4Img(FName(SkNm[FMath::Clamp(Sk.Kind, 0, 7)]), P.X, P.Y, R * 2.f * 0.92f, Ka, true);\n")
s = rep(s, "\t\tLTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT(\"H4MC_pointer_edge\"), A(CM, 1.f));\n"
           "\t\tLTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT(\"H4MC_pointer\"), A(FLinearColor::White, 1.f));\n",
        "\t\tLTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT(\"H4MC_pointer_edge\"), A(CM, 1.f), 0.f, true);   // 線の上（Over）\n"
        "\t\tLTex(P.X - 2.f * K, P.Y - 2.f * K, 26.f * K, 26.f * K, TEXT(\"H4MC_pointer\"), A(FLinearColor::White, 1.f), 0.f, true);\n")
s = rep(s, "\t\tGL->Plates.Add(Tg);\n\t\tif (Pt.Role >= 0) { H4Img(H4LogoTeamNm(Pt.Role, bBlue), Tx + 11.f * K, Ty, 16.f * K, Ka); }",
        "\t\tGL->Over.Add(Tg);   // 線の上（Over）\n\t\tif (Pt.Role >= 0) { H4Img(H4LogoTeamNm(Pt.Role, bBlue), Tx + 11.f * K, Ty, 16.f * K, Ka, true); }")
s = rep(s, "\t\t\tLTex(E.X - 11.f * K, E.Y - 11.f * K, 22.f * K, 22.f * K, TEXT(\"H4MC_arrow\"), A(CMl, 1.f), Ang);",
        "\t\t\tLTex(E.X - 11.f * K, E.Y - 11.f * K, 22.f * K, 22.f * K, TEXT(\"H4MC_arrow\"), A(CMl, 1.f), Ang, true);")
s = rep(s, "H4Img(H4LogoTeamNm(L.Role, bBlue), Q.X, Q.Y, 22.f * K, Ka); { const float Rq",
        "{ FXGearCCHudPlate Dk; Dk.Pos = FVector2f(Q.X - 9.5f * K, Q.Y - 9.5f * K); Dk.Size = FVector2f(19.f * K, 19.f * K); Dk.Style = 6; Dk.Ghost = 1.f; Dk.Chamfer = 9.5f * K; Dk.Tint = A(FLinearColor(0.035f, 0.05f, 0.08f, 0.95f), 1.f); GL->Over.Add(Dk); } "
        "H4Img(H4LogoTeamNm(L.Role, bBlue), Q.X, Q.Y, 22.f * K, Ka, true); { const float Rq")
save(L, s)
commit()
print("OK d7 chamfer")
