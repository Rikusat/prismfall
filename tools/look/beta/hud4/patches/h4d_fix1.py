# -*- coding: utf-8 -*-
"""HUD4d の直し 1（部品 v3 の差し替え・Ric 2026-12-16・docs/94 §2.22「部品 v3」）:
  2 倍の版の使い分け（ウィジェット）: HUD4 部品の板（絵の名前 H4_ / H4S_）ごとに、描く倍率 = 板の高さ ÷（1 倍の絵の高さ × 切り抜きの高さ）を出し、
     xgear.CCHud4X2Above（既定 1.0）を越える板だけ <名>_x2（同じ物を 2 倍で描いた絵）を引く。割りは絵の大きさに対する比 = 2 倍でもそのまま。
     越えない（1080p の多く）= 1 倍のまま。2 倍の絵が無い部品（CC の部品・動く HUD）= 1 倍のまま。記録 [CC-HUD4-X2]（10 秒ごと）
  割り幅（v3 の画素で測り直した = scripts/h4d_inventory.py の ④「伸ばしてよい列」）:
     capture_bar 60 / 60 → 70 / 70（伸ばしてよい列 69〜704）・boost_gauge 60 / 60 → 70 / 70（69〜547）
     feed_row（味方の行から作る）60 / 70 → 108 / 70（板の形と照りの伸ばしてよい列 106〜362）・player_panel 右 64 → 66（150〜399）
  地図の枠: 「絵の (215, 217.5) を地図の中心へ」（v2 の線の箱 8〜422 × 13〜422 の中心）→ v3 の内の八角の中心 (217.4, 216.4)（頂点の表 = 26.4〜408.4 × 31.4〜401.4）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_before  # noqa: E402

W = "XGearCCHudWidget.cpp"
w = load(W)
w = ins_before(w, "int32 UXGearCCHudWidget::PaintPlates(", [
    "// 🔴 HUD4d（部品 v3）: 2 倍の版の使い分け = 描く倍率が口の値を越える HUD4 部品の板だけ <名>_x2 を引く",
    "static float GXGearCCHud4X2Above = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCHud4X2Above(TEXT(\"xgear.CCHud4X2Above\"), GXGearCCHud4X2Above, TEXT(\"CC HUD4d: HUD4 部品の 2 倍の版を使う描く倍率の境（板の高さ ÷ 1 倍の絵の高さ・既定 1.0 = 1 倍の絵を拡大する所だけ 2 倍の版 / 0 = いつも 2 倍 / 99 = 使わない）\"));",
    "namespace",
    "{",
    "\tint32 GH4X2N[2] = { 0, 0 };   // このフレーム: 2 倍にした板・1 倍のままの板（HUD4 部品）",
    "\tTSet<FString> GH4X2Names;",
    "\tfloat GH4X2Max = 0.f;",
    "\tbool H4X2Able(const FName& N) { if (N.IsNone()) { return false; } const FString S = N.ToString(); return (S.StartsWith(TEXT(\"H4_\")) || S.StartsWith(TEXT(\"H4S_\"))) && !S.EndsWith(TEXT(\"_x2\")); }",
    "\tUTexture2D* H4X2Tex(const FName& N)   // 無い物を警告しないで探す（2 倍の版が無い部品は普通）",
    "\t{",
    "\t\tstatic TMap<FName, UTexture2D*> GX2;",
    "\t\tif (UTexture2D** F = GX2.Find(N)) { return *F; }",
    "\t\tconst FString S = N.ToString();",
    "\t\tUTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/UI/CC/T_CC_%s.T_CC_%s\"), *S, *S), nullptr, LOAD_NoWarn | LOAD_Quiet);",
    "\t\tif (T) { T->AddToRoot(); }",
    "\t\tGX2.Add(N, T);",
    "\t\treturn T;",
    "\t}",
    "\tconst FXGearCCHudPlate& H4X2Pick(const FXGearCCHudPlate& In, FXGearCCHudPlate& Tmp)",
    "\t{",
    "\t\tconst bool b1 = H4X2Able(In.Tex), b2 = H4X2Able(In.Tex2);",
    "\t\tif (!b1 && !b2) { return In; }",
    "\t\tUTexture2D* T1 = UXGearCCHudWidget::PartTex(b1 ? In.Tex : In.Tex2);",
    "\t\tif (!T1 || T1->GetSizeY() <= 0) { return In; }",
    "\t\tconst float Vh = (In.Uv.W - In.Uv.Y) > 0.01f ? (In.Uv.W - In.Uv.Y) : 1.f;",
    "\t\tconst float Sc = In.Size.Y / (float(T1->GetSizeY()) * Vh);",
    "\t\tGH4X2Max = FMath::Max(GH4X2Max, Sc);",
    "\t\tif (Sc <= GXGearCCHud4X2Above) { ++GH4X2N[1]; return In; }",
    "\t\tTmp = In;",
    "\t\tbool bAny = false;",
    "\t\tif (b1) { const FName N2(*(In.Tex.ToString() + TEXT(\"_x2\"))); if (H4X2Tex(N2)) { Tmp.Tex = N2; bAny = true; } }",
    "\t\tif (b2) { const FName N2(*(In.Tex2.ToString() + TEXT(\"_x2\"))); if (H4X2Tex(N2)) { Tmp.Tex2 = N2; bAny = true; } }",
    "\t\tif (!bAny) { ++GH4X2N[1]; return In; }",
    "\t\t++GH4X2N[0];",
    "\t\tif (GH4X2Names.Num() < 48) { GH4X2Names.Add(FString::Printf(TEXT(\"%s×%.2f\"), *(b1 ? In.Tex : In.Tex2).ToString(), Sc)); }",
    "\t\treturn Tmp;",
    "\t}",
    "}",
    "",
])
w = rep(w, "\t\tconst FXGearCCHudPlate& P = Arr[i];\n",
        "\t\tFXGearCCHudPlate Px2;\n"
        "\t\tconst FXGearCCHudPlate& P = H4X2Pick(Arr[i], Px2);   // 🔴 HUD4d（部品 v3）: 描く倍率が xgear.CCHud4X2Above を越える HUD4 部品 = 2 倍の版\n")
w = rep(w, "\tif (GXGearCCHud4RectLog > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RECT] このフレームの終わり（残り %d フレーム）\"), GXGearCCHud4RectLog - 1); --GXGearCCHud4RectLog; }",
        "\tif (GXGearCCHud4RectLog > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RECT] このフレームの終わり（残り %d フレーム）\"), GXGearCCHud4RectLog - 1); --GXGearCCHud4RectLog; }\n"
        "\t{\n"
        "\t\t// 🔴 HUD4d: 2 倍の版の記録（10 秒ごと・このフレームの数）\n"
        "\t\tstatic double GX2LogT = -99.0;\n"
        "\t\tconst double Nw = FPlatformTime::Seconds();\n"
        "\t\tif (Nw - GX2LogT >= 10.0 && (GH4X2N[0] + GH4X2N[1]) > 0)\n"
        "\t\t{\n"
        "\t\t\tGX2LogT = Nw;\n"
        "\t\t\tTArray<FString> Ns = GH4X2Names.Array();\n"
        "\t\t\tNs.Sort();\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-X2] 2 倍の版 %d 枚・1 倍のまま %d 枚（このフレーム・描く倍率 > %.2f で 2 倍・最大の倍率 %.2f・画面 %.0f px の高さ）｜ %s\"),\n"
        "\t\t\t       GH4X2N[0], GH4X2N[1], GXGearCCHud4X2Above, GH4X2Max, G.GetLocalSize().Y * G.Scale, *FString::Join(Ns, TEXT(\" \")));\n"
        "\t\t}\n"
        "\t\tGH4X2N[0] = GH4X2N[1] = 0; GH4X2Names.Reset(); GH4X2Max = 0.f;\n"
        "\t}")
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "H4Part3(TEXT(\"capture_bar\"), H4I_capture_bar, Fx - GxL * Sc, Y0, Fw + (GxL + GxR) * Sc, Hd, 60.f, 60.f);",
        "H4Part3(TEXT(\"capture_bar\"), H4I_capture_bar, Fx - GxL * Sc, Y0, Fw + (GxL + GxR) * Sc, Hd, 70.f, 70.f);   /* 🔴 HUD4d: v3 の端の形 = 69 画素まで */")
s = rep(s, "59.f * Sg, 60.f, 60.f, Ae); }", "59.f * Sg, 70.f, 70.f, Ae); }   /* 🔴 HUD4d: v3 の端の形 = 69 画素まで */")
s = rep(s, "H4Part3(TEXT(\"feed_row\"), H4I_feed_row, X0, Yt, Wd, Hd, 60.f, 70.f);",
        "H4Part3(TEXT(\"feed_row\"), H4I_feed_row, X0, Yt, Wd, Hd, 108.f, 70.f);   /* 🔴 HUD4d: v3 の板の形と照りの伸ばしてよい列 = 106〜362 */")
s = rep(s, "const float CapL = 150.f, CapR = 64.f;", "const float CapL = 150.f, CapR = 66.f;   /* 🔴 HUD4d: v3 の伸ばしてよい列 = 150〜399 */")
s = rep(s, "Ox5 + Ow5 * 0.5f - 215.f * Sm, Oy5 + Oh5 * 0.5f - 217.5f * Sm", "Ox5 + Ow5 * 0.5f - 217.4f * Sm, Oy5 + Oh5 * 0.5f - 216.4f * Sm", cnt=2)
s = rep(s, "// 🔴 HUD4: 地図の枠 = minimap_frame（八角・線の箱 8〜422 × 13〜422 = 中心 215, 217.5）を八角の箱に合わせる + すりガラス",
        "// 🔴 HUD4: 地図の枠 = minimap_frame（八角）を八角の箱に合わせる + すりガラス。🔴 HUD4d: 中心 = v3 の内の八角の中心 (217.4, 216.4)（前 = v2 の線の箱 8〜422 × 13〜422 の中心 215, 217.5）")
save(L, s)
commit()
print("OK h4d fix1")
