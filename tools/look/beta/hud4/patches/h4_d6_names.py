# -*- coding: utf-8 -*-
"""HUD4 段 D の直し 4: 会議の画面の小さい字と、字の下限（docs/92 §3 = 1080 で em 22 px・導線のゲートの「画面の字の最小」の行）。
   1. キーの枠の字（左ボタン長押し・1~8・右クリック・Z・C・Space）= UI の字 = 下限で描く（H4Text = 下限で切る）。枠の幅は描いた字の幅から
   2. ステッカーの下の名前・ポインターの名前の札 = 名札（置いた人・指している人）= p228 の名札と同じ扱い（細い書体・xgear.CCHudNamePx = 1080 で 15 px・下限の外）
      → 字に「名札」の印（bName）を足し、名札（試合の機体の上の名札 LookNameAt も）に付ける。画面の字の最小の記録は名札を数えず、名札の数と最小を別に書く
      （黙って甘くしない = 名札でない字は今までどおり全部数える）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = "XGearCCHudWidget.h"
w = load(W)
w = rep(w, "struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; float Track = 0.f; };",
        "struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; float Track = 0.f; bool bName = false; };   // 🔴 HUD4 段 D: bName = 名札（p228 = 字の下限の外）")
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tTn.Pos = FVector2f(X, Y); Tn.S = S; Tn.Px = Px; Tn.Col = Col; Tn.Align = 1; Tn.Face = 1;",
        "\t\tTn.Pos = FVector2f(X, Y); Tn.S = S; Tn.Px = Px; Tn.Col = Col; Tn.Align = 1; Tn.Face = 1; Tn.bName = true;")
s = rep(s, "\t\t\tfor (const FXGearCCHudText& T : HudList.Texts) { if (T.Px < MinPx) { MinPx = T.Px; MinS = T.S; } }\n",
        "\t\t\tint32 NName = 0;\n"
        "\t\t\tfloat MinName = TNumericLimits<float>::Max();\n"
        "\t\t\tfor (const FXGearCCHudText& T : HudList.Texts) { if (T.bName) { ++NName; MinName = FMath::Min(MinName, T.Px); continue; } if (T.Px < MinPx) { MinPx = T.Px; MinS = T.S; } }   // 🔴 HUD4 段 D: 名札（p228）は数えない = 別に書く\n")
s = rep(s, "TEXT(\"[CC-LOOK] %s の画面の字: 最小 em %.1f px（画面の高さ %.0f）= 1080p 換算 %.1f px（決まり ≥ 22）・字 %d 個・最小の字「%s」\"),\n"
           "\t\t\t       XGearCCFlow::StageName(XGearCCFlow::Stage()), MinPx, Hh, MinPx * 1080.f / FMath::Max(1.f, Hh), HudList.Texts.Num(), *MinS.Left(16));",
        "TEXT(\"[CC-LOOK] %s の画面の字: 最小 em %.1f px（画面の高さ %.0f）= 1080p 換算 %.1f px（決まり ≥ 22）・字 %d 個・最小の字「%s」｜ 名札（p228 = 下限の外・数えない）%d 個・最小 1080p 換算 %.1f px\"),\n"
        "\t\t\t       XGearCCFlow::StageName(XGearCCFlow::Stage()), MinPx, Hh, MinPx * 1080.f / FMath::Max(1.f, Hh), HudList.Texts.Num() - NName, *MinS.Left(16), NName, NName > 0 ? MinName * 1080.f / FMath::Max(1.f, Hh) : 0.f);")
# 会議の画面: 小さい字の手 = 名札（細い書体・xgear.CCHudNamePx・bName）
s = rep(s, "\t\tFXGearCCHudText T; T.Pos = FVector2f(Xs, Cys - Px * 0.63f); T.S = S; T.Px = Px; T.Col = A(C, 1.f); T.Align = Align; T.Face = Face;\n"
           "\t\tGL->Texts.Add(T);\n"
           "\t\treturn float(UXGearCCHudWidget::MeasurePx(S, Px, Face, 0.f).X);\n",
        "\t\tconst float Pn = LookNamePx() > 0.f ? LookNamePx() : Px;   // 🔴 名札の大きさ = 試合の機体の上の名札と同じ口（xgear.CCHudNamePx）\n"
        "\t\t(void)Face;\n"
        "\t\tFXGearCCHudText T; T.Pos = FVector2f(Xs, Cys - Pn * 0.63f); T.S = S; T.Px = Pn; T.Col = A(C, 1.f); T.Align = Align; T.Face = 1; T.bName = true;\n"
        "\t\tGL->Texts.Add(T);\n"
        "\t\treturn float(UXGearCCHudWidget::MeasurePx(S, Pn, 1, 0.f).X);\n")
# キーの枠 = UI の字（下限）
s = rep(s, "\t\t\tconst float Tw = SmallText(PX(40.f) + 7.f * K, PY(Cy + 0.5f), Kc[j], FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 14.f * K, 0, 0) / K;   // キーの字 = 14 px（枠の中・Kw は前の見積り）\n",
        "\t\t\tconst float Tw = H4Text(Canvas, PX(40.f) + 7.f * K, PY(Cy + 0.5f), Kc[j], A(FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 1.f), 14.f * K, 0) / K;   // キーの字 = UI の字 = 下限で描く（枠の幅は字の幅から）\n")
s = rep(s, "\t\t\tconst float Tw = SmallText(PX(1505.f) + 8.f * K, PY(922.5f), TEXT(\"Space\"), FLinearColor(0.94f, 0.96f, 0.98f, 1.f), 15.f * K, 0, 0) / K;\n",
        "\t\t\tconst float Tw = H4Text(Canvas, PX(1505.f) + 8.f * K, PY(922.5f), TEXT(\"Space\"), A(FLinearColor(0.94f, 0.96f, 0.98f, 1.f), 1.f), 15.f * K, 0) / K;\n")
# ポインターの札の幅 = 名札の大きさで測る
s = rep(s, "\t\tconst float Tw = float(UXGearCCHudWidget::MeasurePx(Pt.Name, 14.f * K, 0, 0.f).X);",
        "\t\tconst float Tw = float(UXGearCCHudWidget::MeasurePx(Pt.Name, LookNamePx() > 0.f ? LookNamePx() : 14.f * K, 1, 0.f).X);")
save(L, s)
commit()
print("OK d6 names")
