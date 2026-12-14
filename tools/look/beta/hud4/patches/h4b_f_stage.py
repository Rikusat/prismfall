# -*- coding: utf-8 -*-
"""HUD4b 段 F（Ric 2026-12-15・docs/94 §2.21 + REPORT_hud4 の決め 1）の C++ の差し込み。どれも見えだけ（判定・網・規則に触れない）。
  決め 1: xgear.CCHud4TeamTone の既定を 1（部品の青と赤）。
  F1: スキルの絵 = 1.3 倍（1080p で絵の一辺 約 68 → 88 px = 右クリックのゲージの円 86 px）。枠なしのまま・キーの札と間隔も 1.3 倍・
      キーの札の下の端は前の位置のまま（画面の下へ出さない）・右の丸は最後の枠から同じ割合で離す。口 xgear.CCHud4SkillK（既定 1.30 / 1 = 前）。
  F2: 右上のハッシュの板とアイテムの欄 = 0.75 倍（字 = 残高・値段・キー・#n・0.8s も）。右上の角（右の余白・板の上の線）を止めて縮める。
      R の画面の説明の欄も同じ倍率で欄の下へ寄せる・予約の飛ぶ動きの始まりは新しい枠から（同じ式）。口 xgear.CCHud4StoreK（既定 0.75 / 1 = 前）。
      🔴 字の下限（docs/92 §3 = 1080p で 22 px）を、このストアの字だけ倍率まで下げる（Ric の指示「字も一緒に縮める」）= [CC-LOOK] は「小さい字」として別に数える。
  F3: 得点板の下のコアと拠点の印 = 見本の大きさ（1080p で一辺 34 px）・細い線と淡い光・中の暗い塗りは薄く・間隔は前のまま。
      絵（T_CC_H4_coremark_*）でなく線で描く。口 xgear.CCHud4MarkV（既定 1 / 0 = 前の絵）・xgear.CCHud4MarkPx（一辺・1080p の画素・既定 34）。
  F4: 口 1（板ごとの Slate のぼかし）= 形の内の横の帯 3 本（H4MBand = 整える台本が測る）へ。口 xgear.CCHud4BlurBand（既定 1 / 0 = 前の 1 つの箱）。
      ストアの予約中の品の軽いぼかしも同じ帯へ（口 2 でも Slate のぼかしを使っていた）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

# ---- 設定 ----
C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCHud4TeamTone = 0;\n", "static int32 GXGearCCHud4TeamTone = 1;   // 🔴 HUD4b（Ric 2026-12-15 の決め 1）: 既定 = 部品の青と赤\n")
c = rep(c, "TEXT(\"CC HUD4: チームの色の調子。0 = 既定 = チームの色の候補（世界と同じ）/ 1 = HUD4 の部品の青（78, 184, 232）と赤（232, 85, 114）= 棒・得点・制圧の中身・ストアの輪（Ric が決める）\"));\n",
        "TEXT(\"CC HUD4: チームの色の調子。1 = 既定（Ric 2026-12-15）= HUD4 の部品の青（78, 184, 232）と赤（232, 85, 114）= 棒・得点・制圧の中身・ストアの輪 / 0 = 前 = チームの色の候補（世界と同じ）\"));\n"
        "static float GXGearCCHud4SkillK = 1.30f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4SkillK(TEXT(\"xgear.CCHud4SkillK\"), GXGearCCHud4SkillK, TEXT(\"CC HUD4b 段 F1（Ric 2026-12-15）: スキルの絵・キーの札・間隔の倍率（既定 1.30 = 絵の一辺 約 88 px〔1080p〕= 右クリックのゲージの円くらい / 1 = 前）\"));\n"
        "static float GXGearCCHud4StoreK = 0.75f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4StoreK(TEXT(\"xgear.CCHud4StoreK\"), GXGearCCHud4StoreK, TEXT(\"CC HUD4b 段 F2（Ric 2026-12-15）: 右上のハッシュの板とアイテムの欄の倍率（字・R の画面の説明の欄も一緒・既定 0.75 / 1 = 前）\"));\n"
        "static int32 GXGearCCHud4MarkV = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4MarkV(TEXT(\"xgear.CCHud4MarkV\"), GXGearCCHud4MarkV, TEXT(\"CC HUD4b 段 F3（Ric 2026-12-15）: 得点板の下のコアと拠点の印。1 = 既定 = 細い線と淡い光のひし形（見本）/ 0 = 前の絵（T_CC_H4_coremark_*）\"));\n"
        "static float GXGearCCHud4MarkPx = 34.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4MarkPx(TEXT(\"xgear.CCHud4MarkPx\"), GXGearCCHud4MarkPx, TEXT(\"CC HUD4b 段 F3: 印の一辺（ひし形の先から先・1080p の画素・既定 34 = 見本）\"));\n"
        "static int32 GXGearCCHud4BlurBand = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4BlurBand(TEXT(\"xgear.CCHud4BlurBand\"), GXGearCCHud4BlurBand, TEXT(\"CC HUD4b 段 F4（Ric 2026-12-15）: 板ごとの Slate のぼかし（xgear.CCHud4Blur 1・ストアの予約中の品）の形。1 = 既定 = 板の形の内の横の帯 3 本（形の外へ出さない）/ 0 = 前 = 形の外接の箱を角の分だけ内へ寄せた 1 つの箱（得点の紋で 21 % が形の外）\"));\n")
c = rep(c, "int32 Hud4TeamTone() { return GXGearCCHud4TeamTone; }\n",
        "int32 Hud4TeamTone() { return GXGearCCHud4TeamTone; }\n"
        "float Hud4SkillK() { return FMath::Clamp(GXGearCCHud4SkillK, 0.5f, 2.f); }\n"
        "float Hud4StoreK() { return FMath::Clamp(GXGearCCHud4StoreK, 0.4f, 1.5f); }\n"
        "int32 Hud4MarkV() { return GXGearCCHud4MarkV; }\n"
        "float Hud4MarkPx() { return FMath::Clamp(GXGearCCHud4MarkPx, 12.f, 120.f); }\n"
        "int32 Hud4BlurBand() { return GXGearCCHud4BlurBand; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 Hud4TeamTone();\n",
        "\tint32 Hud4TeamTone();\n"
        "\tfloat Hud4SkillK();                 // 🔴 HUD4b 段 F1: xgear.CCHud4SkillK（スキルの絵・キーの札・間隔の倍率・既定 1.30）\n"
        "\tfloat Hud4StoreK();                 // 🔴 HUD4b 段 F2: xgear.CCHud4StoreK（右上のストアの倍率・既定 0.75）\n"
        "\tint32 Hud4MarkV();                  // 🔴 HUD4b 段 F3: xgear.CCHud4MarkV（1 = 細い線の印・0 = 前の絵）\n"
        "\tfloat Hud4MarkPx();                 // 🔴 HUD4b 段 F3: xgear.CCHud4MarkPx（印の一辺・1080p の画素・既定 34）\n"
        "\tint32 Hud4BlurBand();               // 🔴 HUD4b 段 F4: xgear.CCHud4BlurBand（1 = 板ごとのぼかしを形の内の帯 3 本で）\n")
save(Hh, h)

# ---- 字の下限の倍率（F2）----
W = "XGearCCHudWidget.h"
w = load(W)
a = "bool bName = f"
assert w.count(a) == 1
i = w.index(a)
j = w.index(";", i)
w = w[:j + 1] + " bool bSmall = false;   /* 🔴 HUD4b 段 F2: 字の下限（docs/92 §3）より小さい字 = ストアの 0.75 倍（Ric 2026-12-15）。[CC-LOOK] は別に数える */" + w[j + 1:]
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfloat LookMinPx = 0.f;", "\tfloat GTextMinK = 1.f;           // 🔴 HUD4b 段 F2: 字の下限の倍率（ストアの字 = xgear.CCHud4StoreK まで下げる・H4Text が置いて戻す）\n\tfloat GH4RingCx = -1.f, GH4RingCy = -1.f;   // 🔴 HUD4b 段 F1: スキルを大きくした時の右の丸の中心（スキルの塊が置く = 同じフレームの丸が読む）\n\tfloat LookMinPx = 0.f;")
s = rep(s, "T.Px = FMath::Max(KPx * Scale, LookMinPx);", "T.Px = FMath::Max(KPx * Scale, LookMinPx * GTextMinK); T.bSmall = T.Px < LookMinPx - 0.01f;")
s = rep(s, "\t\tconst float Sh = XGearCCCfg::Hud4TextShadow();\n\t\tconst float PxE = FMath::Max(Px, LookMinPx);",
        "\t\tconst float Sh = XGearCCCfg::Hud4TextShadow();\n\t\tconst float PxE = FMath::Max(Px, LookMinPx * MinK);\n\t\tconst float PrevMinK = GTextMinK;\n\t\tGTextMinK = MinK;   // 🔴 HUD4b 段 F2: この字だけ下限を倍率まで下げる")
s = rep(s, "\tfloat H4Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)\n",
        "\tfloat H4Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0, float MinK = 1.f)\n")
s = rep(s, "\t\treturn LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);\n\t}\n\t// キーの札 = keycap",
        "\t\tconst float Wd = LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);\n\t\tGTextMinK = PrevMinK;\n\t\treturn Wd;\n\t}\n\t// キーの札 = keycap")
s = rep(s, "for (const FXGearCCHudText& T : HudList.Texts) { if (T.bName) { ++NName;",
        "int32 NSmall = 0;\n\t\t\tfor (const FXGearCCHudText& T : HudList.Texts) { if (T.bSmall && !T.bName) { ++NSmall; ++NName; MinName = FMath::Min(MinName, T.Px); continue; } if (T.bName) { ++NName;")

# ---- F1: スキル ----
s = rep(s, "const float S = H * (G5 ? 0.080f : 0.100f), Pitch = W * (G5 ? (bAlt5 ? 0.058f : 0.078f) : (bAlt5 ? 0.096f : 0.112f)), Ys = H * (G5 ? 0.855f : 0.824f);",
        "const float SkK = (GH4Live && G5) ? XGearCCCfg::Hud4SkillK() : 1.f;   // 🔴 HUD4b 段 F1（Ric 2026-12-15）: 絵・キーの札・間隔の倍率\n"
        "\t\tconst float S0k = H * (G5 ? 0.080f : 0.100f), P0k = W * (G5 ? (bAlt5 ? 0.058f : 0.078f) : (bAlt5 ? 0.096f : 0.112f)), Ys0k = H * (G5 ? 0.855f : 0.824f);\n"
        "\t\tconst float S = S0k * SkK, Pitch = P0k * SkK, Ys = (SkK == 1.f) ? Ys0k : (Ys0k + S0k + H * 0.030f) - (H * 0.030f * SkK + S);   // キーの札の下の端（枠 + 0.004 + 札 0.026）は前の位置のまま\n"
        "\t\tif (SkK != 1.f && G5)\n"
        "\t\t{\n"
        "\t\t\tconst float Xa = bAlt5 ? W * 0.331f : W * 0.340f, XcL0 = Xa + float(NSl - 1) * P0k, XcL = Xa + float(NSl - 1) * Pitch;\n"
        "\t\t\tconst float Gap0 = (W * 0.570f - H * 0.040f) - (XcL0 + S0k * 0.5f);   // 前 = 最後の枠と右の丸の間\n"
        "\t\t\tGH4RingCx = XcL + S * 0.5f + Gap0 * SkK + H * 0.040f; GH4RingCy = Ys + S * 0.5f;\n"
        "\t\t}\n"
        "\t\telse { GH4RingCx = GH4RingCy = -1.f; }")
n = s.count("const float Kw = H * (G5 ? 0.026f : 0.030f), Ky = G5 ? Ys + S + H * 0.004f : Ys + S - Kw * 0.40f;")
assert n == 2, n
s = s.replace("const float Kw = H * (G5 ? 0.026f : 0.030f), Ky = G5 ? Ys + S + H * 0.004f : Ys + S - Kw * 0.40f;",
              "const float Kw = H * (G5 ? 0.026f : 0.030f) * SkK, Ky = G5 ? Ys + S + H * 0.004f * SkK : Ys + S - Kw * 0.40f;   // 🔴 HUD4b 段 F1: 札も倍率")
s = rep(s, "const float Sw = Sb * 1.55f, Tw = LTextW", "const float Sw = Sb * 1.55f * SkK, Tw = LTextW")
s = rep(s, "const float Sw = Sb * (bSec ? 1.55f : 1.15f)", "const float Sw = Sb * (bSec ? 1.55f : 1.15f) * SkK")
s = rep(s, "Keys[k], bReady ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), Sb * 1.0f, 1);",
        "Keys[k], bReady ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), Sb * 1.0f * SkK, 1);")
s = rep(s, "const float Cx5 = W * 0.570f, Cy5 = H * 0.895f, R5 = H * 0.040f;",
        "const bool bRingK = GH4Live && GH4RingCx > 0.f;   // 🔴 HUD4b 段 F1: スキルを大きくした = 丸は最後の枠から同じ割合で離す（丸の大きさは前のまま）\n"
        "\t\tconst float Cx5 = bRingK ? GH4RingCx : W * 0.570f, Cy5 = bRingK ? GH4RingCy : H * 0.895f, R5 = H * 0.040f;")

# ---- F2: ストア ----
s = rep(s, "const float Si = 0.94f * U, Pitch = 129.f * U, Mr = 24.f * U, Ly0 = 101.f * U;",
        "const float Ks = XGearCCCfg::Hud4StoreK();   // 🔴 HUD4b 段 F2（Ric 2026-12-15）: 右上の角（右の余白・残高の板の線の上 18 U）を止めて縮める\n"
        "\tconst float Si = 0.94f * U * Ks, Pitch = 129.f * U * Ks, Mr = 24.f * U, Ly0 = 18.f * U + 83.f * U * Ks;")
s = rep(s, "H4Text(Canvas, Icx, Ly0 + Lh * 0.70f, FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.70f, 0.75f, 0.84f, 1.f), 10.f * U, 1);",
        "H4Text(Canvas, Icx, Ly0 + Lh * 0.70f, FString::Printf(TEXT(\"#%d\"), Ri + 1), FLinearColor(0.70f, 0.75f, 0.84f, 1.f), 10.f * U * Ks, 1, Ks);")
s = rep(s, "H4Text(Canvas, Icx, Ly0 + Lh + 17.f * U, FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.42f, 0.46f, 0.54f, 1.f), 17.f * U, 1);",
        "H4Text(Canvas, Icx, Ly0 + Lh + 17.f * U * Ks, FString::Printf(TEXT(\"[%d] %s\"), k + 1, *H4Num(Price[k])), (bCan && !bBought) ? FLinearColor::White : FLinearColor(0.42f, 0.46f, 0.54f, 1.f), 17.f * U * Ks, 1, Ks);")
s = rep(s, "const float Rx = Lx0 + Lw * 0.68f, Ry = Ly0 + Lh * 0.60f, Rs = 54.f * Kp;", "const float Rx = Lx0 + Lw * 0.68f, Ry = Ly0 + Lh * 0.60f, Rs = 54.f * Kp * Ks;")
s = rep(s, "H4Text(Canvas, Rx + Rs * 0.5f + 3.f * Kp, Ry, TEXT(\"0.8s\"), FLinearColor(0.86f, 0.90f, 0.96f, 0.92f), 13.f * U, 0);",
        "H4Text(Canvas, Rx + Rs * 0.5f + 3.f * Kp * Ks, Ry, TEXT(\"0.8s\"), FLinearColor(0.86f, 0.90f, 0.96f, 0.92f), 13.f * U * Ks, 0, Ks);")
s = rep(s, "const float Sc = 0.93f * U, Xc0", "const float Sc = 0.93f * U * Ks, Xc0")
s = rep(s, "H4Text(Canvas, Xc0 + 92.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Bal)), FLinearColor::White, 24.f * U, 0);",
        "H4Text(Canvas, Xc0 + 92.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Bal)), FLinearColor::White, 24.f * U * Ks, 0, Ks);")
s = rep(s, "if (Rate > 0) { H4Text(Canvas, Xc0 + 340.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT(\"+%d/s\"), Rate), H3Sub, 15.f * U, 2); }",
        "if (Rate > 0) { H4Text(Canvas, Xc0 + 340.f * Sc, Yc0 + 46.f * Sc, FString::Printf(TEXT(\"+%d/s\"), Rate), H3Sub, 15.f * U * Ks, 2, Ks); }")
s = rep(s, "const float Sp = 0.5f * Kp, Px = W - 448.f * Kp, Py = 242.f * Kp;",
        "const float Sp = 0.5f * Kp * Ks, Px = W - 5.f * Kp - 886.f * Sp, Py = 18.f * U + (242.f * Kp - 18.f * U) * Ks;   // 🔴 HUD4b 段 F2: 同じ倍率で欄の下へ（右の端 = 前の W − 5 Kp）")
s = rep(s, "H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Price[Sel])), FLinearColor::White, 21.f * U, 2);",
        "H4Text(Canvas, Px + 810.f * Sp, Py + 98.f * Sp, FString::Printf(TEXT(\"%s HSH\"), *H4Num(Price[Sel])), FLinearColor::White, 21.f * U * Ks, 2, Ks);")
s = rep(s, "const float S2 = 64.f * Ss, Lift = 14.f * U;", "const float S2 = 64.f * Ss, Lift = 14.f * U * Ks;")
# 予約中の品の軽いぼかし = 帯（F4）
s = rep(s, "\t\t\t\tconst float* Mb = H4MB[H4I_item_slot];\n\t\t\t\tconst float Ch = H4MC[H4I_item_slot] * Si, In = Ch * 0.30f;\n\t\t\t\tFXGearCCHudPlate Pb; Pb.Pos = FVector2f(X + Mb[0] * Si + In, Y + Mb[1] * Si + In); Pb.Size = FVector2f((Mb[2] - Mb[0]) * Si - In * 2.f, (Mb[3] - Mb[1]) * Si - In * 2.f);\n",
        "\t\t\t\tif (XGearCCCfg::Hud4BlurBand() != 0)   // 🔴 HUD4b 段 F4: 形の内の横の帯 3 本（形の外へ出さない）\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tfor (int32 b = 0; b < 3; ++b)\n"
        "\t\t\t\t\t{\n"
        "\t\t\t\t\t\tconst float* Bd = H4MBand[H4I_item_slot][b];\n"
        "\t\t\t\t\t\tif (Bd[2] <= Bd[0] + 1.f || Bd[3] <= Bd[1] + 1.f) { continue; }\n"
        "\t\t\t\t\t\tFXGearCCHudPlate Pb; Pb.Pos = FVector2f(X + Bd[0] * Si, Y + Bd[1] * Si); Pb.Size = FVector2f((Bd[2] - Bd[0]) * Si, (Bd[3] - Bd[1]) * Si); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = Sig * 0.35f;\n"
        "\t\t\t\t\t\tif (GL && Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { GL->Plates.Add(Pb); ++GH4N[1]; }\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t}\n"
        "\t\t\t\telse\n"
        "\t\t\t\t{\n"
        "\t\t\t\tconst float* Mb = H4MB[H4I_item_slot];\n\t\t\t\tconst float Ch = H4MC[H4I_item_slot] * Si, In = Ch * 0.30f;\n\t\t\t\tFXGearCCHudPlate Pb; Pb.Pos = FVector2f(X + Mb[0] * Si + In, Y + Mb[1] * Si + In); Pb.Size = FVector2f((Mb[2] - Mb[0]) * Si - In * 2.f, (Mb[3] - Mb[1]) * Si - In * 2.f);\n")
s = rep(s, "\t\t\t\tif (GL && Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { GL->Plates.Add(Pb); ++GH4N[1]; }\n\t\t\t}\n\t\t\tLTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT(\"H4S_item_slot_reserved_glass\"));",
        "\t\t\t\tif (GL && Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { GL->Plates.Add(Pb); ++GH4N[1]; }\n\t\t\t\t}\n\t\t\t}\n\t\t\tLTex(X, Y, H4W[H4I_item_slot] * Si, H4H[H4I_item_slot] * Si, TEXT(\"H4S_item_slot_reserved_glass\"));")

# ---- F4: 口 1 の板ごとのぼかし = 帯 ----
s = rep(s, "\t\t\tconst float Ax = MapX(Mb[0]), Bx = MapX(Mb[2]);\n",
        "\t\t\tif (XGearCCCfg::Hud4BlurBand() != 0)   // 🔴 HUD4b 段 F4（Ric 2026-12-15）: 形の内の横の帯 3 本（H4MBand・形の外 0 画素）\n"
        "\t\t\t{\n"
        "\t\t\t\tfor (int32 b = 0; b < 3; ++b)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst float* Bd = H4MBand[Ix][b];\n"
        "\t\t\t\t\tif (Bd[2] <= Bd[0] + 1.f || Bd[3] <= Bd[1] + 1.f) { continue; }\n"
        "\t\t\t\t\tconst float Ux = MapX(Bd[0]), Vx = MapX(Bd[2]);\n"
        "\t\t\t\t\tFXGearCCHudPlate Pq; Pq.Pos = FVector2f(FMath::Min(Ux, Vx), Y + Bd[1] * Ky); Pq.Size = FVector2f(FMath::Abs(Vx - Ux), (Bd[3] - Bd[1]) * Ky); Pq.Style = 8; Pq.Chamfer = 0.f; Pq.Fill = Sig;\n"
        "\t\t\t\t\tif (Pq.Size.X > 2.f && Pq.Size.Y > 2.f) { Arr.Add(Pq); ++GH4N[1]; }\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t\telse\n"
        "\t\t\t{\n"
        "\t\t\tconst float Ax = MapX(Mb[0]), Bx = MapX(Mb[2]);\n")
s = rep(s, "\t\t\tif (Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { Arr.Add(Pb); ++GH4N[1]; }\n\t\t}\n\t\tFXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 9;",
        "\t\t\tif (Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { Arr.Add(Pb); ++GH4N[1]; }\n\t\t\t}\n\t\t}\n\t\tFXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 9;")

# ---- F3: 印 ----
s = rep(s, "\t\t\tconst float D = Sz * 0.87f, Dh = D * H4H[Ix] / FMath::Max(1.f, H4W[Ix]);\n\t\t\tLTex(Xc - D * 0.5f, Yc - Dh * 0.5f, D, Dh, Nm);\n\t\t\tconst float Rr = Sz * 0.31f;\n",
        "\t\t\tfloat Rr = Sz * 0.31f;\n"
        "\t\t\tif (XGearCCCfg::Hud4MarkV() != 0)\n"
        "\t\t\t{\n"
        "\t\t\t\t// 🔴 HUD4b 段 F3（Ric 2026-12-15・見本 hud4_store_icons_v5_mock）: 細い線のひし形 + 淡い光（外へ 2 重の太い薄い線）+ 中心の小さな塗り・中の暗い塗りは薄く。一辺 = xgear.CCHud4MarkPx（1080p）\n"
        "\t\t\t\tconst float Kh = H / 1080.f, R = XGearCCCfg::Hud4MarkPx() * Kh * 0.5f;\n"
        "\t\t\t\tconst FLinearColor Lc = OwnS < 0 ? FLinearColor(0.80f, 0.85f, 0.92f, 1.f) : XGearCCCfg::Hud4TeamColor(OwnS, Mine);\n"
        "\t\t\t\tauto Fill = [&](float Rf, const FLinearColor& Fc)   // ひし形の塗り = 1 画素の横の帯（重ねない = 半透明でも縞にならない）\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst float Y0 = FMath::RoundToFloat(Yc - Rf), Y1 = FMath::RoundToFloat(Yc + Rf);\n"
        "\t\t\t\t\tfor (float Yy = Y0; Yy < Y1; Yy += 1.f) { const float Hw = Rf * (1.f - FMath::Abs(Yy + 0.5f - Yc) / FMath::Max(0.5f, Rf)); if (Hw > 0.25f) { LTile(Canvas, Xc - Hw, Yy, Hw * 2.f, 1.f, Fc); } }\n"
        "\t\t\t\t};\n"
        "\t\t\t\tauto Dia = [&](float Rd, const FLinearColor& Dc, float Th)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tLLine(nullptr, Xc, Yc - Rd, Xc + Rd, Yc, Dc, Th); LLine(nullptr, Xc + Rd, Yc, Xc, Yc + Rd, Dc, Th);\n"
        "\t\t\t\t\tLLine(nullptr, Xc, Yc + Rd, Xc - Rd, Yc, Dc, Th); LLine(nullptr, Xc - Rd, Yc, Xc, Yc - Rd, Dc, Th);\n"
        "\t\t\t\t};\n"
        "\t\t\t\tFill(R, FLinearColor(0.039f, 0.055f, 0.086f, 0.28f));   // 中の暗い塗り = 薄く\n"
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.10f), 7.f * Kh);     // 淡い光（外の太い薄い線 2 重）\n"
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.24f), 3.6f * Kh);\n"
        "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.30f);\n"
        "\t\t\t\tDia(R, FLinearColor(Ll.R, Ll.G, Ll.B, 0.96f), 1.6f * Kh);     // 細い線\n"
        "\t\t\t\tFill(R * 0.34f, FLinearColor(Ll.R, Ll.G, Ll.B, 0.92f));      // 中心の小さな塗り\n"
        "\t\t\t\tRr = R * 1.25f;\n"
        "\t\t\t}\n"
        "\t\t\telse\n"
        "\t\t\t{\n"
        "\t\t\tconst float D = Sz * 0.87f, Dh = D * H4H[Ix] / FMath::Max(1.f, H4W[Ix]);\n\t\t\tLTex(Xc - D * 0.5f, Yc - Dh * 0.5f, D, Dh, Nm);\n"
        "\t\t\t}\n")
save(L, s)
commit()
print("OK f stage")
