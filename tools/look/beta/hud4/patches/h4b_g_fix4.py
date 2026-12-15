# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 4（直し 3 の後に撮り直して見本と並べた残り）:
  ① G4 ダメージの合計の板: 見本 = 部品の四角の置き場に照準の印（丸 + 十字・四角の中心から 5 px 右）・小さな見出し「与えたダメージ」（約 14 px・数の上）・
     数は板の右の端から約 20 px 内（UE = 四角が空のまま「□」・見出しなし・数が右の端に触れていた）
  ② G4 シールドを割った行: 見本 = 字の終わりは右の斜めの印の約 23 px 手前（UE = 斜めの印に重なった）→ 字を 50 px 左へ・行の板（notif_bar）は見本で目立たない → 不透明度 0.35
  ③ G3 勝ちのカメラ: 見本 = 機体を正面から近く（画面の幅の約半分）/ UE = 斜め前・遠く（約 4 分の 1）→ 距離 520 → 300 cm・高さ 160 → 90・横 120 → 0（口の既定）
  ④ G4 妨害の乱れ: 見本は粒がもっと細かく多く、色ずれが濃い → 粒 60 → 160・色の写しの不透明度 0.55 → 0.70（字 0.60 → 0.75）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tH4Text(Canvas, X0 + Pw - 30.f * Sc, Y0 + 92.f * Sc, H4Num(FMath::RoundToInt(GDmgTot)), FLinearColor::White, 26.f * K * Pop, 2);\n",
        "\t\tH4Text(Canvas, X0 + Pw - 80.f * Sc, Y0 + 92.f * Sc + 4.f * K, H4Num(FMath::RoundToInt(GDmgTot)), FLinearColor::White, 26.f * K * Pop, 2);   // 🔴 直し 4: 右の端から約 20 px 内（見本）\n"
        "\t\t{\n"
        "\t\t\t// 🔴 直し 4（見本）: 四角の置き場に照準の印（丸 + 十字）・小さな見出し「与えたダメージ」\n"
        "\t\t\tconst float Ix = X0 + 87.f * Sc + 5.f * K, Iy = Y0 + 94.f * Sc + 1.f * K, Lw2 = FMath::Max(1.f, 1.6f * K);\n"
        "\t\t\tconst FLinearColor Ic(0.95f, 0.97f, 1.f, 0.95f);\n"
        "\t\t\tH3Arc(Ix, Iy, 5.5f * K, 1.f, Ic, Lw2);\n"
        "\t\t\tLLine(nullptr, Ix - 10.5f * K, Iy, Ix - 3.5f * K, Iy, Ic, Lw2); LLine(nullptr, Ix + 3.5f * K, Iy, Ix + 10.5f * K, Iy, Ic, Lw2);\n"
        "\t\t\tLLine(nullptr, Ix, Iy - 10.5f * K, Ix, Iy - 3.5f * K, Ic, Lw2); LLine(nullptr, Ix, Iy + 3.5f * K, Ix, Iy + 10.5f * K, Ic, Lw2);\n"
        "\t\t}\n"
        "\t\tH4Text(Canvas, X0 + 87.f * Sc + 22.f * K, Y0 + 94.f * Sc - 15.f * K, TEXT(\"与えたダメージ\"), FLinearColor(0.85f, 0.88f, 0.93f, 0.95f), 14.f * K, 0, 0.64f);\n")
s = rep(s, "\t\t\tH4Part(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Sc, A, 1.f, true);",
        "\t\t\tH4Part(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Sc, A * 0.35f, 1.f, true);   // 🔴 直し 4: 見本 = 行の板は目立たない")
s = rep(s, "\t\t\tconst float Xt = X1 - 22.f * K - Tw;", "\t\t\tconst float Xt = X1 - 72.f * K - Tw;   // 🔴 直し 4: 字の終わりは右の斜めの印の手前（見本）")
s = rep(s, "R.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.55f * I);", "R.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.70f * I);")
s = rep(s, "C.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.55f * I);", "C.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.70f * I);")
s = rep(s, "R.Pos.X -= Os * 0.8f; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * 0.6f * I);", "R.Pos.X -= Os * 0.8f; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * 0.75f * I);")
s = rep(s, "C.Pos.X += Os * 0.8f; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * 0.6f * I);", "C.Pos.X += Os * 0.8f; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * 0.75f * I);")
s = rep(s, "\t\tconst int32 Ns = FMath::RoundToInt(60.f * I * Kb);", "\t\tconst int32 Ns = FMath::RoundToInt(160.f * I * Kb);   // 🔴 直し 4: 見本の粒はもっと多い")
save(L, s)
C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCH4VicCamDist = 520.f, GXGearCCH4VicCamH = 160.f, GXGearCCH4VicCamSide = 120.f;",
        "static float GXGearCCH4VicCamDist = 300.f, GXGearCCH4VicCamH = 90.f, GXGearCCH4VicCamSide = 0.f;   // 🔴 HUD4b 段 G 直し 4: 見本 = 正面から近く（前 = 520・160・120 = 斜め前・遠い）")
c = rep(c, "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの機体の前の距離（cm・既定 520）\")", "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの機体の前の距離（cm・既定 300 = 見本 / 前 520）\")")
c = rep(c, "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの高さ（cm・既定 160）\")", "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの高さ（cm・既定 90 = 見本 / 前 160）\")")
c = rep(c, "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの横のずれ（cm・既定 120 = 斜め前）\")", "TEXT(\"CC HUD4b 段 G3: 勝ちのカメラの横のずれ（cm・既定 0 = 正面 = 見本 / 前 120 = 斜め前）\")")
save(C, c)
commit()
print("OK g fix4")
