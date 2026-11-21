# -*- coding: utf-8 -*-
"""p159 — 批評役の 3 ラウンド目（tools/look/cc_final/crit/README.md）の共通の指摘への直し（UMG の版 = xgear.CCHudLook 2 の側だけ）。
   ① 頭上の印: 相手 = 逆三角 ▽・味方 = 菱形 ◇（色を抜いても分かる）+ 暗い下線で白い結晶の前でも立つ。名札は 45 m より遠い味方では出さない（役の字だけ）= 重なって潰れない。
   ② 「撃破 <名前>」の板: 照準の上 → 中央下（docs/89 §7.2）・板の色をほかの板にそろえる。
   ③ 「撃破された」は中央下の板 1 か所（スキルの枠と左下の板には出さない）。
   ④ 終盤・延長の行は短く（帯と同じ文を 2 か所に出さない）・区切りの帯の間は出さない。決着の帯は大きく。
   ⑤ コアの札: 争奪の間は満ちを出さない。「減速」に理由。F の枠 =「奥の手 n%」。奥の手が使える光の走りはゆっくり 1 種類。
   ⑥ 小さい字の下限（1600×900 で字の高さ 13 px = em 18.5 px）。⑦ 地図を濃く・印の字を大きく。
   py -3 -X utf8 tools/look/cc_final/p159_round3_fixes.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    jobs = []
    # ════ Look.cpp ════
    p, crlf, s = load("XGearCCHUDLook.cpp")
    if "LookMinPx" in s:
        print("もう当たっている")
        return 0
    n = "Look.cpp"
    # ⑥ 小さい字の下限
    s = rep(s, "\tconst float KPx = 13.f;          // Canvas の倍率 1 の字 ≒ em 13 画素（一覧の字の大きさへの換算）\n",
            "\tconst float KPx = 13.f;          // Canvas の倍率 1 の字 ≒ em 13 画素（一覧の字の大きさへの換算）\n"
            "\tfloat LookMinPx = 0.f;           // 一覧の字の下限（em の画素）= 画面の高さ × 0.0205（900 p で 18.5 = 字の高さ 13 px・docs/92 §3）。フレームの頭で置く\n", n)
    s = rep(s, "\t\t\tT.Pos = FVector2f(X, Y); T.S = S; T.Px = KPx * Scale; T.Col = Col; T.Align = Align;\n",
            "\t\t\tT.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align;\n", n)
    s = rep(s, "\t\tif (GL) { return UXGearCCHudWidget::MeasurePx(S, KPx * Scale).X; }\n", "\t\tif (GL) { return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx)).X; }\n", n)
    s = rep(s, "\t\tif (GL) { return KPx * Scale * 1.3f; }\n", "\t\tif (GL) { return FMath::Max(KPx * Scale, LookMinPx) * 1.3f; }\n", n)
    s = rep(s, "\tHudList.Reset();\n\tGL = bList ? &HudList : nullptr;\n",
            "\tHudList.Reset();\n\tGL = bList ? &HudList : nullptr;\n\tLookMinPx = (bList && Canvas) ? Canvas->ClipY * 0.0205f : 0.f;\n", n)
    # ⑤ コアの札: 争奪の間は満ちを出さない
    s = rep(s, "\t\tconst bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f;\n", "\t\tconst bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !(GL && bContest);   // 新しい見え: 争奪の間は満ちを出さない（何の量か読めない）\n", n)
    # ④ 4 行目を短く・帯の間は出さない
    s = rep(s, "\t\telse if (bOver) { S = TEXT(\"延長 — 負けている側がコアの内部を離れると終わる\"); C = Hot; }\n\t\telse if (bEndg) { S = TEXT(\"終盤 — 橋が倒れた・上からコアへ降りられる\"); C = Amber; }\n",
            "\t\telse if (bOver) { S = GL ? TEXT(\"延長\") : TEXT(\"延長 — 負けている側がコアの内部を離れると終わる\"); C = Hot; }\n"
            "\t\telse if (bEndg) { S = GL ? TEXT(\"終盤\") : TEXT(\"終盤 — 橋が倒れた・上からコアへ降りられる\"); C = Amber; }\n", n)
    s = rep(s, "\t\tif (!S.IsEmpty()) { LText(Canvas, F, W * 0.5f, Py + H * 0.103f, S, C, Sb * 0.95f, 1); }\n",
            "\t\tif (!S.IsEmpty() && !(GL && bLookBannerOn)) { LText(Canvas, F, W * 0.5f, Py + H * 0.101f, S, C, Sb * (GL ? 1.15f : 0.95f), 1); }   // 帯が出ている間は同じ知らせを出さない\n", n)
    # ④ 決着の帯は大きく
    s = rep(s, "\t\tLTile(Canvas, 0.f, H * 0.205f, W, H * 0.085f, FLinearColor(0.01f, 0.02f, 0.04f, (GL ? 0.62f : 0.50f) * A));\n"
               "\t\tLTile(Canvas, 0.f, H * 0.205f, W, H * 0.004f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.9f * A));\n"
               "\t\tif (GL) { LTile(Canvas, 0.f, H * 0.286f, W, H * 0.002f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.45f * A)); }\n"
               "\t\tLText(Canvas, F, W * 0.5f, H * 0.218f, LookBanner, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, A), Sb * 2.7f, 1);\n",
            "\t\tif (GL && bStay)\n"
            "\t\t{\n"
            "\t\t\t// 決着 = 開始や終盤の帯より重く（高さ 2 倍・字 1.6 倍・チームの色の面）\n"
            "\t\t\tLTile(Canvas, 0.f, H * 0.170f, W, H * 0.160f, FLinearColor(LookBannerC.R * 0.10f, LookBannerC.G * 0.10f, LookBannerC.B * 0.12f, 0.78f));\n"
            "\t\t\tLTile(Canvas, 0.f, H * 0.170f, W, H * 0.006f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.95f));\n"
            "\t\t\tLTile(Canvas, 0.f, H * 0.324f, W, H * 0.006f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.95f));\n"
            "\t\t\tLText(Canvas, F, W * 0.5f, H * 0.186f, LookBanner, Lift(LookBannerC, 0.35f), Sb * 4.4f, 1);\n"
            "\t\t\tLText(Canvas, F, W * 0.5f, H * 0.282f, FString::Printf(TEXT(\"%d — %d\"), FMath::FloorToInt(G->Score(Mine)), FMath::FloorToInt(G->Score(Theirs))), FLinearColor::White, Sb * 1.6f, 1);\n"
            "\t\t}\n"
            "\t\telse\n"
            "\t\t{\n"
            "\t\tLTile(Canvas, 0.f, H * 0.205f, W, H * 0.085f, FLinearColor(0.01f, 0.02f, 0.04f, (GL ? 0.70f : 0.50f) * A));\n"
            "\t\tLTile(Canvas, 0.f, H * 0.205f, W, H * 0.004f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.9f * A));\n"
            "\t\tif (GL) { LTile(Canvas, 0.f, H * 0.286f, W, H * 0.002f, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, 0.45f * A)); }\n"
            "\t\tLText(Canvas, F, W * 0.5f, H * 0.218f, LookBanner, FLinearColor(LookBannerC.R, LookBannerC.G, LookBannerC.B, A), Sb * 2.7f, 1);\n"
            "\t\t}\n", n)
    # ③ 倒された時: 左下の板とスキルの枠には出さない
    s = rep(s, "\t\t\tLText(Canvas, F, X0, Y0 + H * 0.040f, TEXT(\"撃破された\"), Hot, Sb * 1.5f);\n\t\t\tLookHpGhost = 0.f;\n",
            "\t\t\tif (!b2) { LText(Canvas, F, X0, Y0 + H * 0.040f, TEXT(\"撃破された\"), Hot, Sb * 1.5f); }   // 新しい見え = 中央下の板 1 か所だけ（docs/92 §3）\n\t\t\tLookHpGhost = 0.f;\n", n)
    s = rep(s, "\t\t\tif (Me->bDead) { Why = TEXT(\"撃破\"); }\n\t\t\telse if (Me->StatusBits & 4) { Why = TEXT(\"封印\"); }\n\t\t\telse if (Me->StatusBits & 1) { Why = TEXT(\"麻痺\"); }\n"
               "\t\t\telse if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = bUltReady ? FString(TEXT(\"使える\")) : FString::Printf(TEXT(\"%d%%\"), int32(Me->NetSkill.Ult)); }\n",
            "\t\t\tif (Me->bDead) { Why = b2 ? TEXT(\"\") : TEXT(\"撃破\"); }\n\t\t\telse if (Me->StatusBits & 4) { Why = TEXT(\"封印\"); }\n\t\t\telse if (Me->StatusBits & 1) { Why = TEXT(\"麻痺\"); }\n"
            "\t\t\telse if (k == 2) { bReady = bUltReady; CdK = float(Me->NetSkill.Ult) / 100.f; Why = bUltReady ? FString(TEXT(\"使える\")) : FString::Printf(TEXT(\"%d%%\"), int32(Me->NetSkill.Ult)); }\n", n)
    # ⑤ 奥の手: 光の走りはゆっくり・F の枠 =「奥の手 n%」
    s = rep(s, "\t\t\t\tif (bUltReady) { Sweep = FMath::Fmod(Rt, 0.9f) / 0.9f * 1.4f - 0.2f; Rainbow = 1.f; }\n",
            "\t\t\t\tif (bUltReady) { Sweep = FMath::Fmod(Rt, 1.8f) / 1.8f * 1.6f - 0.3f; Rainbow = 1.f; }   // 1.8 秒ごとにゆっくり 1 本（docs/92 §2 の表は 0.9 秒 → 落ち着かないので倍へ）\n", n)
    s = rep(s, "\t\t\t\tLText(Canvas, F, Xk + Bw * 0.34f, Y0 + Bh * 0.46f, Why, bUltReady",
            "\t\t\t\tLText(Canvas, F, Xk + Bw * 0.34f, Y0 + Bh * 0.46f, (k == 2 && !bUltReady && !Why.IsEmpty() && !(Me->StatusBits & 5)) ? FString::Printf(TEXT(\"奥の手 %s\"), *Why) : Why, bUltReady", n)
    s = rep(s, "Sb * (bReady ? 1.05f : 1.4f));\n", "Sb * ((bReady || k == 2) ? 1.15f : 1.4f));\n", n)
    s = rep(s, "\t\tconst float Bw = W * (b2 ? 0.118f : 0.108f), Bh = H * (b2 ? 0.074f : 0.064f),", "\t\tconst float Bw = W * (b2 ? 0.132f : 0.108f), Bh = H * (b2 ? 0.078f : 0.064f),", n)
    # ⑤ 減速に理由
    s = rep(s, "Rows.Add({ FString(b2 ? TEXT(\"減速\") : TEXT(\"減速（ビームか区画の内に居る間）\")), 1 }); }", "Rows.Add({ FString(b2 ? TEXT(\"減速・ビームか区画の内に居る間\") : TEXT(\"減速（ビームか区画の内に居る間）\")), 1 }); }", n)
    # ⑦ 地図を濃く・字を大きく
    s = rep(s, "\tif (GL) { LPlate(Canvas, Mx, My, Mw, Mh, FLinearColor(0.02f, 0.03f, 0.06f, 0.46f), EdgeLit, 0.08f); }\n", "\tif (GL) { LPlate(Canvas, Mx, My, Mw, Mh, FLinearColor(0.015f, 0.025f, 0.055f, 0.64f), EdgeLit, 0.08f); }\n", n)
    s = rep(s, "\tconst FLinearColor Road(0.70f, 0.76f, 0.90f, 0.30f);\n", "\tconst FLinearColor Road(0.70f, 0.76f, 0.90f, GL ? 0.50f : 0.30f);\n", n)
    s = rep(s, "FString::Printf(TEXT(\"%d\"), Ks + 1), C, Sb * 0.8f, 1);\n", "FString::Printf(TEXT(\"%d\"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1);\n", n)
    jobs.append((p, crlf, s))

    # ════ HUD.cpp ════
    p, crlf, s = load("XGearCCHUD.cpp")
    n = "HUD.cpp"
    # ① 頭上の印の形
    s = rep(s, "\t\t\t\t\tDrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, MkT); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, MkT);\n"
               "\t\t\t\t\tDrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, MkT); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, MkT);\n",
            "\t\t\t\t\tif (LookIsList())\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\t\t// 🔴 批評役 3 ラウンド目: 相手 = 逆三角 ▽・味方 = 菱形 ◇（色を抜いても分かる = docs/92 §2）。暗い下線を先に引く（白い結晶の前でも立つ）\n"
            "\t\t\t\t\t\tconst FLinearColor Dk(0.f, 0.f, 0.02f, 0.75f);\n"
            "\t\t\t\t\t\tfor (int32 Pass = 0; Pass < 2; ++Pass)\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst FLinearColor Cc = Pass == 0 ? Dk : Tc;\n"
            "\t\t\t\t\t\t\tconst float Th = Pass == 0 ? MkT + 3.f : MkT;\n"
            "\t\t\t\t\t\t\tif (bAlly) { DrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Cc, Th); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Cc, Th); DrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Cc, Th); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Cc, Th); }\n"
            "\t\t\t\t\t\t\telse { const float Rw = R * 1.15f; DrawLine(Sp.X - Rw, Sp.Y - R * 0.8f, Sp.X + Rw, Sp.Y - R * 0.8f, Cc, Th); DrawLine(Sp.X + Rw, Sp.Y - R * 0.8f, Sp.X, Sp.Y + R, Cc, Th); DrawLine(Sp.X, Sp.Y + R, Sp.X - Rw, Sp.Y - R * 0.8f, Cc, Th); }\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t}\n"
            "\t\t\t\t\telse\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\tDrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, MkT); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, MkT);\n"
            "\t\t\t\t\tDrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, MkT); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, MkT);\n"
            "\t\t\t\t\t}\n", n)
    # ① 名札: 45 m より遠い味方は役の字だけ
    s = rep(s, "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.022f, FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag), Tc, 1.5f * H / 1080.f, 1); } else {\n",
            "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.026f, (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag), Tc, 1.7f * H / 1080.f, 1); } else {\n", n)
    s = rep(s, "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, Sp.Y - R - H * 0.032f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.5f * H / 1080.f, 1); } else {\n",
            "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, Sp.Y - R - H * 0.038f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.9f * H / 1080.f, 1); } else {\n", n)
    # ② 撃破の板 → 中央下・板の色をそろえる
    s = rep(s, "\t\t\t\t\t\t\tLookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.320f, Wk2 + H * 0.032f, LookTextH(Sk) + H * 0.012f, FLinearColor(0.08f, 0.02f, 0.01f, 0.62f), true);\n"
               "\t\t\t\t\t\t\tLookTextAt(Cx, H * 0.325f, Kn, FLinearColor(1.f, 0.6f, 0.35f), Sk, 1);\n",
            "\t\t\t\t\t\t\tLookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.700f, Wk2 + H * 0.032f, LookTextH(Sk) + H * 0.012f, FLinearColor(0.015f, 0.025f, 0.055f, 0.70f), true);   // 中央下（docs/89 §7.2）・ほかの板と同じ色\n"
            "\t\t\t\t\t\t\tLookTextAt(Cx, H * 0.705f, Kn, FLinearColor(1.f, 0.72f, 0.45f), Sk, 1);\n", n)
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
