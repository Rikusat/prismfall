# -*- coding: utf-8 -*-
"""HUD4f 直し 1（Ric 2026-12-16・docs/94 §2.24・部品 kill_notice v1）
  1 味方の HP が 25 % 以下 = 琥珀 #FFB030（自分の板は今のまま）
  2 撃破の知らせ「敵の名前 撃破」（照準の中心 + 72 px・入れ替え・R / M / リスポーン待ちの間は出さない）
  3 倒された時の札「敵の名前 に撃破された」（見出しの上 213 px・画面の入りと一緒に入る・点滅しない・見出しと一緒に消える）
  4 見本の口（xgear.CCH4KillMock・xgear.CCH4KillAt）
  5 測りの口（xgear.CCH4KillNotice・xgear.CCHudAllyShieldBar）
  + 字の種類 5 = 日本語の太字（BIZ UDPゴシック Bold）・字の横の切り抜き（ClipX1 = 左から拭き出す）・板ごとのすりガラスの暗さ（GH4DarkOv）
  + 計器: xgear.CCKillTest（形 A で人の機体に撃破の手柄を付ける台本・製品では無い）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before  # noqa: E402

# ─── 字の横の切り抜き（ClipX1）───
WH = load("XGearCCHudWidget.h")
WH = rep(WH, "float ClipY0 = 0.f, ClipY1 = 0.f;", "float ClipY0 = 0.f, ClipY1 = 0.f, ClipX1 = 0.f; /* 🔴 HUD4f: ClipX1 > 0 = 字を画素の x < ClipX1 だけ描く（撃破の知らせの字を左から拭き出す）*/")
save("XGearCCHudWidget.h", WH)

W = load("XGearCCHudWidget.cpp")
W = rep(W,
        "\t\t\tFTextClip(FSlateWindowElementList& InO, const FGeometry& Gm, const FXGearCCHudText& Tt, float Iv) : O(InO), b(Tt.ClipY1 > Tt.ClipY0)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (!b) { return; }\n"
        "\t\t\t\tconst FVector2D A = Gm.LocalToAbsolute(FVector2D(0.0, double(Tt.ClipY0 * Iv))), B = Gm.LocalToAbsolute(FVector2D(double(Gm.GetLocalSize().X), double(Tt.ClipY1 * Iv)));\n",
        "\t\t\tFTextClip(FSlateWindowElementList& InO, const FGeometry& Gm, const FXGearCCHudText& Tt, float Iv) : O(InO), b(Tt.ClipY1 > Tt.ClipY0 || Tt.ClipX1 > 0.f)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (!b) { return; }\n"
        "\t\t\t\tconst bool bY = Tt.ClipY1 > Tt.ClipY0;   // 🔴 HUD4f: 横の切り抜き（ClipX1）も = 縦は帯が無ければ全部\n"
        "\t\t\t\tconst double Y0 = bY ? double(Tt.ClipY0 * Iv) : 0.0, Y1 = bY ? double(Tt.ClipY1 * Iv) : double(Gm.GetLocalSize().Y), X1 = (Tt.ClipX1 > 0.f) ? double(Tt.ClipX1 * Iv) : double(Gm.GetLocalSize().X);\n"
        "\t\t\t\tconst FVector2D A = Gm.LocalToAbsolute(FVector2D(0.0, Y0)), B = Gm.LocalToAbsolute(FVector2D(X1, Y1));\n")
W = rep(W, "(Face < 2 || Face == 4)", "(Face < 2 || Face >= 4)", 2)   # 🔴 HUD4f: 字の種類 5（日本語の太字）も字の幅のまま測る
W = rep(W, "(T.Face < 2 || T.Face == 4)", "(T.Face < 2 || T.Face >= 4)", 2)
save("XGearCCHudWidget.cpp", W)

# ─── 字の種類 5 = 日本語の太字 ───
C = load("XGearCCCfg.cpp")
C = rep(C, "\tif (Face == 4) { return HudFontOfSet(8, 2); }",
        "\tif (Face == 5)   // 🔴 HUD4f（docs/94 §2.24・README「撃破」= 日本語の太字）: 字の種類 5 = 欧字 Chakra Petch Bold Italic + 日本語 BIZ UDPゴシック Bold（SIL OFL・assets/fonts/cand/bizudpgothic）\n"
        "\t{\n"
        "\t\tstatic UFont* GJpBold = nullptr;\n"
        "\t\tstatic bool bTriedJb = false;\n"
        "\t\tif (GJpBold) { return GJpBold; }\n"
        "\t\tUFont* Fb5 = HudFontOfSet(8, 0);\n"
        "\t\tif (bTriedJb) { return Fb5; }\n"
        "\t\tbTriedJb = true;\n"
        "\t\tUFont* Base5 = GEngine ? GEngine->GetSmallFont() : nullptr;\n"
        "\t\tconst FString Dir5 = FPaths::ProjectContentDir() / TEXT(\"XGearFonts\") / TEXT(\"cand\");\n"
        "\t\tconst FString L5 = Dir5 / TEXT(\"ChakraPetch-Italic-Bold.ttf\"), J5 = Dir5 / TEXT(\"BIZUDPGothic-Bold.ttf\");\n"
        "\t\tif (!Base5 || !IFileManager::Get().FileExists(*L5) || !IFileManager::Get().FileExists(*J5))\n"
        "\t\t{\n"
        "\t\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-FONT] 🔴 字の種類 5（日本語の太字）の書体が無い（%s / %s）= 組 8 の字 0 で描く\"), *L5, *J5);\n"
        "\t\t\treturn Fb5;\n"
        "\t\t}\n"
        "\t\tUFont* F5 = NewObject<UFont>(GetTransientPackage(), TEXT(\"XGearCCHudFontJpBold\"));\n"
        "\t\tF5->AddToRoot();\n"
        "\t\tF5->FontCacheType = EFontCacheType::Runtime;\n"
        "\t\tF5->LegacyFontSize = Base5->LegacyFontSize;\n"
        "\t\tFTypefaceEntry& D5 = F5->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();\n"
        "\t\tD5.Name = TEXT(\"Regular\");\n"
        "\t\tD5.Font = FFontData(L5, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);\n"
        "\t\tFTypefaceEntry& Fe5 = F5->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();\n"
        "\t\tFe5.Name = TEXT(\"Regular\");\n"
        "\t\tFe5.Font = FFontData(J5, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);\n"
        "\t\tGJpBold = F5;\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FONT] 字の種類 5（日本語の太字）= 欧字 ChakraPetch-Italic-Bold + 日本語 BIZUDPGothic-Bold\"));\n"
        "\t\treturn F5;\n"
        "\t}\n"
        "\tif (Face == 4) { return HudFontOfSet(8, 2); }")
C = rep(C, "\tif (Face == 4) { return Dy[2][2]; }", "\tif (Face == 5) { return Dy[3][2]; }   // 🔴 HUD4f: 日本語の太字（組 3 = BIZ UDPゴシックの組の縦）\n\tif (Face == 4) { return Dy[2][2]; }")
save("XGearCCCfg.cpp", C)

# ─── HUD ───
HH = load("XGearCCHUD.h")
HH = ins_after(HH, "void DrawH4Band(class AXGearCCPawn* Me, const class AXGearCCGameState* G);", [
    "void DrawH4KillNotice(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 HUD4f: 撃破の知らせ（照準の少し下・入れ替え）",
])
save("XGearCCHUD.h", HH)

L = load("XGearCCHUDLook.cpp")
L = ins_after(L, "int32 GFaceForce = -1;", [
    "float GTextClipX1 = 0.f;           // 🔴 HUD4f: > 0 = この間に足す字を画素の x < これだけ描く（撃破の知らせの字を左から拭き出す）",
    "float GH4DarkOv = -1.f;            // 🔴 HUD4f: ≥ 0 = この間のすりガラスの暗い色の濃さ（撃破の知らせ = 0.28・ほかの板 = xgear.CCHud4Dark 0.18）",
])
L = rep(L, "T.Track = (T.Face < 2 || T.Face == 4) ? GTrack : 0.f;", "T.Track = (T.Face < 2 || T.Face >= 4) ? GTrack : 0.f; T.ClipX1 = GTextClipX1;")
L = rep(L, "(Fc < 2 || Fc == 4) ? GTrack : 0.f", "(Fc < 2 || Fc >= 4) ? GTrack : 0.f")
L = rep(L, "P.P0 = XGearCCCfg::Hud4White(); P.P1 = XGearCCCfg::Hud4Dark();", "P.P0 = XGearCCCfg::Hud4White(); P.P1 = (GH4DarkOv >= 0.f) ? GH4DarkOv : XGearCCCfg::Hud4Dark();")
# 1 味方の HP の低い色
L = rep(L,
        "\t\t\t// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑（前と同じく 0.25 以下は赤 = 基の色だけをチームの色から緑へ）\n",
        "\t\t\t// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑。🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 0.25 以下 = 琥珀 #FFB030（赤だと赤チームのシールドの棒と同じ色）\n")
L = rep(L,
        "\t\t\tconst FLinearColor Hc = R.K > 0.25f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f);   // 緑 = 自分の板の HP と同じ色\n",
        "\t\t\tconst FLinearColor HcLow = FLinearColor::FromSRGBColor(FColor(255, 176, 48, 245));   // #FFB030（Slate の色は線形 = sRGB から写す）\n"
        "\t\t\tconst FLinearColor Hc = R.K > 0.25f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : HcLow;   // 緑 = 自分の板の HP と同じ色\n")
# 5 シールドの棒の測りの口
L = rep(L, "float LookH4AllyLogT = -99.f;\n",
        "float LookH4AllyLogT = -99.f;\n"
        "int32 GXGearCCHudAllyShieldBar = 1;\n"
        "FAutoConsoleVariableRef CVarXGearCCHudAllyShieldBar(TEXT(\"xgear.CCHudAllyShieldBar\"), GXGearCCHudAllyShieldBar, TEXT(\"CC HUD4f（測り）: 味方の行のシールドの棒（溝と中身）。1 = 既定 / 0 = 描かない（重さの A-B-A）\"));\n")
L = rep(L, "\t\tH3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));   // 空の所 = 暗い溝（シールド）\n",
        "\t\tif (GXGearCCHudAllyShieldBar != 0) { H3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f)); }   // 空の所 = 暗い溝（シールド）\n")
L = rep(L, "\t\t\tif (R.Ks > 0.002f) { H3Bar(Canvas, Bx0, By0, Fw * R.Ks, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }\n",
        "\t\t\tif (R.Ks > 0.002f && GXGearCCHudAllyShieldBar != 0) { H3Bar(Canvas, Bx0, By0, Fw * R.Ks, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }\n")
# 呼ぶ所
L = rep(L, "DrawH4Top(Me, G); DrawH4Band(Me, G);", "DrawH4Top(Me, G); DrawH4Band(Me, G); DrawH4KillNotice(Me, G);")

# 2・3・4 の道具（帯の名前空間の後）
L = ins_before(L, "void AXGearCCHUD::H4BandPush(int32 Kind, const FString& A, const FString& B, bool bOwn)", [
    "namespace",
    "{",
    "\t// ════ 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24・部品 kill_notice v1）: 撃破の知らせ「敵の名前 撃破」・倒された時の札「敵の名前 に撃破された」════",
    "\tint32 GXGearCCH4KillNotice = 1;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillNotice(TEXT(\"xgear.CCH4KillNotice\"), GXGearCCH4KillNotice, TEXT(\"CC HUD4f: 撃破の知らせ（自分が敵を倒した時 = 撃破の手柄が自分に付いた時・画面の中央の照準の少し下に「敵の名前 撃破」）。1 = 既定 / 0 = 出さない\"));",
    "\tint32 GXGearCCH4DeathPlate = 1;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4DeathPlate(TEXT(\"xgear.CCH4DeathPlate\"), GXGearCCH4DeathPlate, TEXT(\"CC HUD4f: 倒された時の札（リスポーンの画面の見出しの上に「敵の名前 に撃破された」）。1 = 既定 / 0 = 出さない\"));",
    "\tint32 GXGearCCH4KillMock = 0;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillMock(TEXT(\"xgear.CCH4KillMock\"), GXGearCCH4KillMock, TEXT(\"CC HUD4f（見本の場面）: 1 = 撃破の知らせを 1 つ（SABLE・3 秒ごとに入る → 留まる → 出る）/ 2 = 見本の動画の流れ（0 秒 SABLE → 1.25 秒 VESPER で入れ替え → 出る・4 秒ごと）。1 以上 = リスポーンの見本の場面（xgear.CCHudMock 3）の倒した敵も SABLE（サポート）\"));",
    "\tfloat GXGearCCH4KillAt = -1.f;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillAt(TEXT(\"xgear.CCH4KillAt\"), GXGearCCH4KillAt, TEXT(\"CC HUD4f（撮る）: 見本の流れ（xgear.CCH4KillMock）の時刻を止める（秒・既定 −1 = 動く）\"));",
    "\tfloat GXGearCCH4KillDark = 0.28f;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillDark(TEXT(\"xgear.CCH4KillDark\"), GXGearCCH4KillDark, TEXT(\"CC HUD4f: 撃破の知らせ・倒された時の札のすりガラスの暗い色（既定 0.28 = README・ほかの板は 0.18 = xgear.CCHud4Dark）\"));",
    "\tfloat GXGearCCH4KillY = 72.f;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillY(TEXT(\"xgear.CCH4KillY\"), GXGearCCH4KillY, TEXT(\"CC HUD4f: 撃破の知らせの縦の位置 = 照準の中心から下へ（1080p の画素・既定 72）\"));",
    "\tfloat GXGearCCH4DeathY = 213.f;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4DeathY(TEXT(\"xgear.CCH4DeathY\"), GXGearCCH4DeathY, TEXT(\"CC HUD4f: 倒された時の札の縦の位置（板の真ん中・1080p の画素・既定 213）\"));",
    "\tint32 GXGearCCH4KillJpFace = 5;",
    "\tFAutoConsoleVariableRef CVarXGearCCH4KillJpFace(TEXT(\"xgear.CCH4KillJpFace\"), GXGearCCH4KillJpFace, TEXT(\"CC HUD4f: 「撃破」「に撃破された」の字の種類（5 = 既定 = 日本語の太字 = BIZ UDPゴシック Bold / 0 = HUD のふつうの字 = IBM Plex Sans JP Medium）\"));",
    "\tstruct FH4KnLook { float Ag = 1.f, Al = 1.f, At = 1.f, Sx = 1.f, K = 1.f, Wp = 1.f, Dy = 0.f; };   // すりガラス・線・字の濃さ / 横の大きさ / 線の見える割合（真ん中から）/ 字の見える割合（左から）/ 縦のずれ（画素）",
    "\t// README: 入る = すりガラス 0 → 1 を 0.12 秒・横 0.92 → 1.00 を 0.20 秒・線は真ん中から両端へ 0.16 秒・字は 0.08 秒から 0.16 秒で左から（どれも減速）/",
    "\t//         入り終わって 1.6 秒留まる / 出る = 0.20 秒（加速）で濃さ 1 → 0・横 1.00 → 0.96",
    "\tFH4KnLook H4KnLookAt(float T, bool bExit = true)",
    "\t{",
    "\t\tFH4KnLook L;",
    "\t\tL.Ag = H4EaseO(T / 0.12f); L.Sx = 0.92f + 0.08f * H4EaseO(T / 0.20f); L.K = H4EaseO(T / 0.16f); L.Wp = H4EaseO((T - 0.08f) / 0.16f);",
    "\t\tif (bExit && T >= 1.80f) { const float E = H4EaseI((T - 1.80f) / 0.20f); L.Ag *= 1.f - E; L.Al = 1.f - E; L.At = 1.f - E; L.Sx = 1.f - 0.04f * E; }",
    "\t\treturn L;",
    "\t}",
    "\t// 入れ替え = 古い方は 0.12 秒（減速）で 6 px 上へ動きながら消え、横の大きさ 0.94 へ（B = 入れ替えた瞬間の姿）",
    "\tFH4KnLook H4KnLookOld(const FH4KnLook& B, float U, float K)",
    "\t{",
    "\t\tFH4KnLook L = B;",
    "\t\tconst float E = H4EaseO(U / 0.12f);",
    "\t\tL.Ag *= 1.f - E; L.Al *= 1.f - E; L.At *= 1.f - E;",
    "\t\tL.Sx = B.Sx + (0.94f - B.Sx) * E; L.Dy = -6.f * K * E;",
    "\t\treturn L;",
    "\t}",
    "\t// 板の線の層（3 つ割り = 左の端 0〜70・右の端 370〜440 は伸ばさない）を、真ん中から Kr の割合だけ描く（入る時に線が真ん中から両端へ伸びる）",
    "\tvoid H4KnLines(float X, float Y, float Wd, float Hd, float Kr, const FLinearColor& Tint)",
    "\t{",
    "\t\tusing namespace XGearCCHudPartsGen;",
    "\t\tconst int32 Ix = H4I_kill_notice;",
    "\t\tif (!GL || Kr <= 0.001f || Tint.A <= 0.005f) { return; }",
    "\t\tconst float Tw = H4W[Ix], Th = H4H[Ix], Ky = Hd / FMath::Max(1.f, Th), Cap = 70.f, Cw = Cap * Ky;",
    "\t\tconst float Cx = X + Wd * 0.5f, Hw = Wd * 0.5f * FMath::Clamp(Kr, 0.f, 1.f), V0 = Cx - Hw, V1 = Cx + Hw;",
    "\t\tconst float Sx[4] = { X, X + Cw, X + Wd - Cw, X + Wd };   // 画面の区切り",
    "\t\tconst float Su[4] = { 0.f, Cap, Tw - Cap, Tw };          // 絵の区切り",
    "\t\tfor (int32 s = 0; s < 3; ++s)",
    "\t\t{",
    "\t\t\tconst float A = FMath::Max(Sx[s], V0), B = FMath::Min(Sx[s + 1], V1);",
    "\t\t\tif (B - A <= 0.01f || Sx[s + 1] - Sx[s] <= 0.01f) { continue; }",
    "\t\t\tconst float Ka = (A - Sx[s]) / (Sx[s + 1] - Sx[s]), Kb = (B - Sx[s]) / (Sx[s + 1] - Sx[s]);",
    "\t\t\tFXGearCCHudPlate P; P.Pos = FVector2f(A, Y); P.Size = FVector2f(B - A, Hd); P.Style = 2; P.Tex = H4LineNm(TEXT(\"kill_notice\"), Ix); P.Tint = Tint;",
    "\t\t\tP.Uv = FVector4f((Su[s] + (Su[s + 1] - Su[s]) * Ka) / Tw, 0.f, (Su[s] + (Su[s + 1] - Su[s]) * Kb) / Tw, 1.f);",
    "\t\t\tGL->Plates.Add(P);",
    "\t\t}",
    "\t\t++GH4N[0];",
    "\t}",
    "\t// 板 + 字（名前 = 敵のチームの色・字の種類 4 = Chakra Petch Bold Italic 30 px / 続き = 白・日本語の太字）。字の並びの中心 = 板の中心・名前との間 14 px。",
    "\t//   板の幅 = 字の幅 + 124 px・高さ 60 px（1080p で等倍）。Cx, Cy = 板の真ん中（画面の画素）・K = 高さ / 1080",
    "\tvoid H4KnDraw(UCanvas* C, float Cx, float Cy, float K, const FString& Name, const FLinearColor& NameCol, const FString& Suf, float SufPx, const FH4KnLook& L)",
    "\t{",
    "\t\tusing namespace XGearCCHudPartsGen;",
    "\t\tif (!GL || (L.Ag <= 0.005f && L.Al <= 0.005f && L.At <= 0.005f)) { return; }",
    "\t\tconst float PxN = 30.f * K, PxS = SufPx * K, Gap = Name.IsEmpty() ? 0.f : 14.f * K;",
    "\t\tconst int32 Fj = FMath::Clamp(GXGearCCH4KillJpFace, 0, 5);",
    "\t\tGFaceForce = 4;",
    "\t\tconst float Wn = Name.IsEmpty() ? 0.f : LTextW(C, XGearCCCfg::HudFont(), Name, PxN / KPx);",
    "\t\tGFaceForce = Fj;",
    "\t\tconst float Ws = LTextW(C, XGearCCCfg::HudFont(), Suf, PxS / KPx);",
    "\t\tGFaceForce = -1;",
    "\t\tconst float Tw = Wn + Gap + Ws;",
    "\t\tconst float W0 = FMath::Max(140.f * K, FMath::RoundToFloat(Tw + 124.f * K)), Hd = FMath::RoundToFloat(60.f * K), Wd = W0 * L.Sx;",
    "\t\tconst float X = (L.Sx >= 0.999f) ? FMath::RoundToFloat(Cx - Wd * 0.5f) : Cx - Wd * 0.5f, Y = FMath::RoundToFloat(Cy + L.Dy - Hd * 0.5f);   // 留まる間は整数の画素",
    "\t\t{",
    "\t\t\tconst float Pd = GH4DarkOv;",
    "\t\t\tGH4DarkOv = FMath::Clamp(GXGearCCH4KillDark, 0.f, 1.f);   // README: 暗い色 28 %（後ろが何でも字が読めるように）",
    "\t\t\tH4Glass(TEXT(\"kill_notice\"), H4I_kill_notice, X, Y, Wd, Hd, L.Ag, 70.f, 70.f, false, false);",
    "\t\t\tGH4DarkOv = Pd;",
    "\t\t}",
    "\t\tH4KnLines(X, Y, Wd, Hd, L.K, FLinearColor(1.f, 1.f, 1.f, L.Al));",
    "\t\tif (L.At > 0.005f && L.Wp > 0.001f)",
    "\t\t{",
    "\t\t\tconst float Xt = FMath::RoundToFloat(X + Wd * 0.5f - Tw * 0.5f), Yc = Y + Hd * 0.5f;",
    "\t\t\tconst float Pc = GTextClipX1;",
    "\t\t\tGTextClipX1 = (L.Wp < 0.999f) ? FMath::Max(0.5f, Xt + Tw * L.Wp) : 0.f;   // 左から拭き出す",
    "\t\t\tif (!Name.IsEmpty()) { GFaceForce = 4; H4Text(C, Xt, Yc, Name, FLinearColor(NameCol.R, NameCol.G, NameCol.B, L.At), PxN, 0); }",
    "\t\t\tGFaceForce = Fj;",
    "\t\t\tH4Text(C, Xt + Wn + Gap, Yc, Suf, FLinearColor(1.f, 1.f, 1.f, L.At), PxS, 0);",
    "\t\t\tGFaceForce = -1;",
    "\t\t\tGTextClipX1 = Pc;",
    "\t\t}",
    "\t}",
    "\t// 撃破の知らせの状態（本物）: 今の 1 つと、入れ替えで出る古い方。時刻 = 動きの時計（実時間 ÷ xgear.CCH4MotionSlow）",
    "\tstruct FH4KnItem { FString Name; int32 Team = -1; float T0 = 0.f, TL = 0.f; FH4KnLook LAt; };",
    "\tFH4KnItem GKnCur, GKnOld;",
    "\tbool bGKnCur = false, bGKnOld = false;",
    "\tTWeakObjectPtr<AXGearCCPawn> GKnPawn;",
    "\tint32 GKnPrevKills = -1, GKnPend = 0;",
    "\tfloat GKnLastRowT = -1e9f, GKnPendT = -1.f, GKnLogT = -99.f;",
    "\tint32 GKnN[4] = { 0, 0, 0, 0 };   // 記録: 出した・入れ替えた・名前が届かず捨てた・手柄の数",
    "\tvoid H4KnStart(const FString& Name, int32 Team, float Now)",
    "\t{",
    "\t\tif (bGKnCur && Now - GKnCur.T0 < 2.f)   // まだ出ている = 入れ替え（中央にはいつも 1 つ）",
    "\t\t{",
    "\t\t\tGKnOld = GKnCur; GKnOld.TL = Now; GKnOld.LAt = H4KnLookAt(Now - GKnCur.T0); bGKnOld = true; ++GKnN[1];",
    "\t\t}",
    "\t\tGKnCur.Name = Name; GKnCur.Team = Team; GKnCur.T0 = Now; bGKnCur = true; ++GKnN[0];",
    "\t}",
    "}",
    "",
])

# 2 撃破の知らせ（DrawH4Band の後）
L = ins_before(L, "static int32 GXGearCCResp4V4 = 1;", [
    "// 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 撃破の知らせ = 自分が敵を倒した時（撃破の手柄が自分に付いた時 = 成績の撃破 CCStats.Kills が増えた時・持ち主だけに配る）、",
    "//   画面の中央・照準の中心 + 72 px（1080p）に「敵の名前 撃破」。名前 = 撃破の列（KillFeed）の自分の行の倒された側（届くまで 1 秒待つ）。続けて倒した = 新しい方で入れ替える。",
    "//   R のストア・M の全体図・リスポーン待ちの画面の間は出さない（ほかの知らせと同じ = 時間は進む）",
    "void AXGearCCHUD::DrawH4KillNotice(AXGearCCPawn* Me, const AXGearCCGameState* G)",
    "{",
    "\tif (!GL || !Me || !G || GXGearCCH4KillNotice == 0 || GXGearCCH4Motion == 0) { return; }",
    "\tconst float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, NowR = GetWorld()->GetRealTimeSeconds(), Now = NowR / H4Slow();",
    "\tauto NetNm = [this]() -> const TCHAR* { return GetNetMode() == NM_Client ? TEXT(\"クライアント\") : (GetNetMode() == NM_Standalone ? TEXT(\"1 人\") : TEXT(\"サーバー\")); };   // 記録の行だけ（毎フレームの文字の操作をしない）",
    "\t// ① 手柄を数える（見本の場面の間も数える）",
    "\tconst int32 Kc = int32(Me->CCStats.Kills);",
    "\tif (GKnPawn.Get() != Me)",
    "\t{",
    "\t\tGKnPawn = Me; GKnPrevKills = Kc; GKnPend = 0; GKnPendT = -1.f; GKnLastRowT = -1e9f; bGKnCur = bGKnOld = false;",
    "\t\tfor (const FXGearCCKillRow& Rw : G->KillFeed) { if (Rw.Killer == Me->NameTag) { GKnLastRowT = FMath::Max(GKnLastRowT, Rw.Time); } }   // 前からの行は使わない",
    "\t}",
    "\tif (Kc > GKnPrevKills) { GKnPend += Kc - GKnPrevKills; GKnN[3] += Kc - GKnPrevKills; if (GKnPendT < 0.f) { GKnPendT = NowR; } }",
    "\tGKnPrevKills = Kc;",
    "\tif (GKnPend > 0)",
    "\t{",
    "\t\tconst FXGearCCKillRow* Rw = nullptr;",
    "\t\tfor (int32 i = G->KillFeed.Num() - 1; i >= 0; --i) { const FXGearCCKillRow& Q = G->KillFeed[i]; if (Q.Killer == Me->NameTag && int32(Q.KillerTeam) == int32(Me->Team) && Q.Time > GKnLastRowT + 0.0001f) { Rw = &Q; break; } }",
    "\t\tif (Rw)",
    "\t\t{",
    "\t\t\tGKnLastRowT = Rw->Time;",
    "\t\t\tconst bool bRep = bGKnCur && Now - GKnCur.T0 < 2.f;",
    "\t\t\tH4KnStart(Rw->Victim, int32(Rw->VictimTeam), Now);",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-H4KILL] 撃破の知らせ: 出した「%s 撃破」（%s・手柄 +%d = 撃破 %d・撃破の列の時刻 %.2f・届くまで %.2f 秒・入れ替え %d）\"), *Rw->Victim, NetNm(), GKnPend, Kc, Rw->Time, NowR - GKnPendT, bRep ? 1 : 0);",
    "\t\t\tGKnPend = 0; GKnPendT = -1.f;",
    "\t\t}",
    "\t\telse if (NowR - GKnPendT > 1.f)",
    "\t\t{",
    "\t\t\t++GKnN[2];",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-H4KILL] 🔴 撃破の知らせ: 手柄 +%d（撃破 %d）の撃破の列の行が 1 秒で届かなかった = 出さない（%s）\"), GKnPend, Kc, NetNm());",
    "\t\t\tGKnPend = 0; GKnPendT = -1.f;",
    "\t\t}",
    "\t}",
    "\t// ② 描く物 = 今（A）と入れ替えで出る古い方（B）",
    "\tconst FLinearColor Ce = XGearCCCfg::Hud4TeamColor(1 - Me->Team, Me->Team);",
    "\tFString An, Bn; FLinearColor Ac = Ce, Bc = Ce; FH4KnLook Al, Bl; bool bA = false, bB = false;",
    "\tif (GXGearCCH4KillMock >= 1)",
    "\t{",
    "\t\t// 見本の場面: 1 = SABLE を 3 秒ごと / 2 = 見本の動画の流れ（0 秒 SABLE → 1.25 秒 VESPER で入れ替え）を 4 秒ごと",
    "\t\tconst float Cyc = (GXGearCCH4KillMock >= 2) ? 4.f : 3.f;",
    "\t\tconst float Tm = (GXGearCCH4KillAt >= 0.f) ? GXGearCCH4KillAt : FMath::Fmod(Now, Cyc);",
    "\t\tif (GXGearCCH4KillMock >= 2 && Tm >= 1.25f)",
    "\t\t{",
    "\t\t\tAn = TEXT(\"VESPER\"); Al = H4KnLookAt(Tm - 1.25f); bA = Tm - 1.25f < 2.f;",
    "\t\t\tif (Tm - 1.25f < 0.12f) { Bn = TEXT(\"SABLE\"); Bl = H4KnLookOld(H4KnLookAt(1.25f), Tm - 1.25f, K); bB = true; }",
    "\t\t}",
    "\t\telse { An = TEXT(\"SABLE\"); Al = H4KnLookAt(Tm); bA = Tm < 2.f; }",
    "\t}",
    "\telse",
    "\t{",
    "\t\tif (bGKnCur) { const float T = Now - GKnCur.T0; if (T >= 2.f) { bGKnCur = false; } else { An = GKnCur.Name; Ac = XGearCCCfg::Hud4TeamColor(GKnCur.Team, Me->Team); Al = H4KnLookAt(T); bA = true; } }",
    "\t\tif (bGKnOld) { const float U = Now - GKnOld.TL; if (U >= 0.12f) { bGKnOld = false; } else { Bn = GKnOld.Name; Bc = XGearCCCfg::Hud4TeamColor(GKnOld.Team, Me->Team); Bl = H4KnLookOld(GKnOld.LAt, U, K); bB = true; } }",
    "\t}",
    "\t// ③ 出さない間（時間は進む）",
    "\tconst bool bBlock = GH4RespTop || XGearCCCfg::StoreOpen() || XGearCCCfg::MapOpen();",
    "\tif ((bA || bB) && !bBlock)",
    "\t{",
    "\t\tFTopLayer Tl(&HudListTop);",
    "\t\tconst float Cx = W * 0.5f, Cy = H * 0.5f + GXGearCCH4KillY * K;",
    "\t\tif (bB) { H4KnDraw(Canvas, Cx, Cy, K, Bn, Bc, TEXT(\"撃破\"), 26.f, Bl); }",
    "\t\tif (bA) { H4KnDraw(Canvas, Cx, Cy, K, An, Ac, TEXT(\"撃破\"), 26.f, Al); }",
    "\t}",
    "\tif (NowR < GKnLogT - 11.f) { GKnLogT = -99.f; }",
    "\tif (NowR - GKnLogT >= 10.f)",
    "\t{",
    "\t\tGKnLogT = NowR;",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-H4KILL] 記録（%s）: 手柄 %d・出した %d・入れ替えた %d・名前が届かず捨てた %d ｜ 今 %s・見本 %d・止めた時刻 %.2f・出さない間 %d\"), NetNm(), GKnN[3], GKnN[0], GKnN[1], GKnN[2],",
    "\t\t       bA ? *An : TEXT(\"無し\"), GXGearCCH4KillMock, GXGearCCH4KillAt, bBlock ? 1 : 0);",
    "\t}",
    "}",
    "",
])

# 3 倒された時の札（リスポーンの画面）
L = rep(L, "\tint32 GRespSweepLog = 0;", "\tbool bGRespPlateLog = false;   // 🔴 HUD4f: この倒れで倒された時の札の行を出した\n\tint32 GRespSweepLog = 0;")
L = rep(L, "GRespSweepLog = 0; } RespEndT = -1.f; }", "GRespSweepLog = 0; bGRespPlateLog = false; } RespEndT = -1.f; }")
L = rep(L, "\tif (bMock3) { if (Mock == 3) { KTeam = 1 - int32(Me->Team); KRole = 4; KName = TEXT(\"REON\"); } }",
        "\tif (bMock3) { if (Mock == 3) { KTeam = 1 - int32(Me->Team); KRole = (GXGearCCH4KillMock >= 1) ? 2 : 4; KName = (GXGearCCH4KillMock >= 1) ? TEXT(\"SABLE\") : TEXT(\"REON\"); } }   // 🔴 HUD4f: 見本の口 1 以上 = 見本の画と同じ SABLE（サポート）")
L = ins_before(L, "\t// 4. 輪・線・台（60 ms ずつずらす）", [
    "\t// 🔴 HUD4f（Ric 2026-12-16・docs/94 §2.24）: 倒された時の札 = 見出しの上（1080p で縦 213 px = 制圧の棒と見出しの間）に「敵の名前 に撃破された」（撃破の知らせと同じ板）。",
    "\t//    リスポーンの画面の入りと一緒に入る（0 秒から）・点滅しない・見出しと一緒に消える。倒した敵が居ない（落ちた等）= 出さない。輪の上の小さな名前の行は残す",
    "\tif (bKiller && !KName.IsEmpty() && GXGearCCH4DeathPlate != 0)",
    "\t{",
    "\t\tconst float Ka = Out * Kfg * HeadA;",
    "\t\tFH4KnLook Lk = H4KnLookAt(T, false);",
    "\t\tLk.Ag *= Ka; Lk.Al *= Ka; Lk.At *= Ka;",
    "\t\tH4KnDraw(Canvas, PX(960.f), GXGearCCH4DeathY * K, K, KName, Kc, TEXT(\"に撃破された\"), 24.f, Lk);",
    "\t\tif (!bGRespPlateLog && Ka > 0.5f) { bGRespPlateLog = true; UE_LOG(LogTemp, Warning, TEXT(\"[CC-H4KILL] 倒された時の札: 「%s に撃破された」（倒した敵 = チーム %d・ロール %d・見本の場面 %d）\"), *KName, KTeam, KRole, Mock); }",
    "\t}",
])
save("XGearCCHUDLook.cpp", L)

# ─── 計器: 撃破の手柄の台本（製品では無い）───
RH = load("XGearCCRules.h")
RH = rep(RH, "\tbool bHitTestDone = false;   // xgear.CCHitTest\n", "\tbool bHitTestDone = false;   // xgear.CCHitTest\n\tbool bKillTestDone = false;  // 🔴 HUD4f: xgear.CCKillTest\n")
save("XGearCCRules.h", RH)
R = load("XGearCCRules.cpp")
R = rep(R, "\tTickClock(Dt);\n\tLogT += Dt;\n",
        "#if !UE_BUILD_SHIPPING\n"
        "\t// 🔴 HUD4f（計器）: 撃破の手柄の台本 = 試合の頭から <秒> に、人の機体がいちばん近い敵を倒す（撃破の知らせが形 A のクライアントに届くかの確かめ・製品では無い）\n"
        "\tif (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest)\n"
        "\t{\n"
        "\t\tAXGearCCPawn* Hk = nullptr;\n"
        "\t\tfor (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hk = P; } } }\n"
        "\t\tAXGearCCPawn* Ek = nullptr;\n"
        "\t\tfloat Bk = 1e18f;\n"
        "\t\tif (Hk) { for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->Team != Hk->Team && !P->bDead) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hk->GetActorLocation()); if (D2 < Bk) { Bk = D2; Ek = P; } } } } }\n"
        "\t\tif (Hk && Ek)\n"
        "\t\t{\n"
        "\t\t\tbKillTestDone = true;\n"
        "\t\t\tKill(Ek, Hk, TEXT(\"台本 撃破の手柄\"));\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 撃破の手柄の台本: %s が %s を倒した（%.0f m・%s の撃破 %d）\"), MatchT(), *Hk->NameTag, *Ek->NameTag, FMath::Sqrt(Bk) / 100.f, *Hk->NameTag, int32(Hk->CCStats.Kills));\n"
        "\t\t}\n"
        "\t}\n"
        "#endif\n"
        "\tTickClock(Dt);\n\tLogT += Dt;\n")
R = rep(R, "static float GXGearCCHitTest = 0.f;\n",
        "static float GXGearCCHitTest = 0.f;\n"
        "#if !UE_BUILD_SHIPPING\n"
        "static float GXGearCCKillTest = 0.f;   // 🔴 HUD4f（計器）\n"
        "static FAutoConsoleVariableRef CVarXGearCCKillTest(TEXT(\"xgear.CCKillTest\"), GXGearCCKillTest, TEXT(\"CC HUD4f（計器）: 試合の頭から <秒> に、人の機体がいちばん近い敵を倒す（撃破の手柄 = 撃破の知らせが形 A のクライアントに届くかの確かめ）。既定 0・製品では無い\"));\n"
        "#endif\n")
save("XGearCCRules.cpp", R)
commit()
print("OK hf fix1")
