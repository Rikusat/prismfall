# -*- coding: utf-8 -*-
"""HUD4i 差し込み 1（計器と直し。全部に戻す口）:
  A. 撮る口: 試合開始の合図（区切りの帯）の歳をそろえる xgear.CCShotBannerAge（Cheat・既定 −1 = そろえない）+ 1 行の記録
  B. ストアの長押しの輪（材 M_CC_UI_Radial）: 開発の版（エディタ）だけ、影（シェーダー）を先に揃える xgear.CCH4RadialEnsure（既定 1・0 = 前）+ 計器 [CC-HUD4-RAD]
  C. 細い全円の 12 時の切れ目を閉じる xgear.CCH4ArcClose（画面の画素・既定 1.5・0 = 前）
  D. 倒された時の前の板を、リスポーンの画面が出ている間は描かない xgear.CCH4DeadOld（既定 0・1 = 前 = 描く）+ 計器
  E. 撃破の印（相手の位置の印）の計器: 出た時・消えた時の 1 行ずつ（歳・実時間）
  F. 許可表（測る版）に A・C・D の口を足す
"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

# ---------------- XGearCCHUDLook.cpp ----------------
P = load("XGearCCHUDLook.cpp")

# A. 合図の歳
P = rep(P, "\tconst float Age = GetWorld()->GetTimeSeconds() - LookBannerT;\n",
        "\tconst float AgeLive = GetWorld()->GetTimeSeconds() - LookBannerT;\n"
        "\t// 🔴 HUD4i（Ric 2026-12-18・REPORT_hud4i.md §1）: 撮る口 17 が時間を止める瞬間の「合図の歳」は、ランごとに 0〜1 フレーム分ずれる（広がる輪は 10 ms で 0.83 px）\n"
        "\t//    → 撮る時だけ、歳を決まった値へそろえる（見た目だけ・既定 −1 = そろえない = 製品の見えは前のまま）\n"
        "\tconst float Age = (GXGearCCShotBannerAge >= 0.f) ? GXGearCCShotBannerAge : AgeLive;\n"
        "\tif (GXGearCCShotBannerAge >= 0.f && !LookBanner.IsEmpty() && FMath::Abs(GXGearCCShotBannerAge - GShotBannerAgeLogged) > 1e-5f)\n"
        "\t{\n"
        "\t\tGShotBannerAgeLogged = GXGearCCShotBannerAge;\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 合図の歳をそろえた（撮る口・xgear.CCShotBannerAge）: 手元 %.4f 秒 → %.4f 秒（%s）\"), AgeLive, GXGearCCShotBannerAge, *LookBanner);\n"
        "\t\tif (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT(\"banner\"), FString::Printf(TEXT(\"合図の歳 手元 %.4f 秒 → そろえた %.4f 秒\"), AgeLive, GXGearCCShotBannerAge)); }\n"
        "\t}\n")
# 口の定義 = DrawLookTop の前（ファイルの頭の方の無名の名前空間に置く = GH4RespTop の所）
P = rep(P, "\tbool GH4RespTop = false;   // 🔴 HUD4 段 C",
        "\tfloat GXGearCCShotBannerAge = -1.f;   // 🔴 HUD4i\n"
        "\tFAutoConsoleVariableRef CVarXGearCCShotBannerAge(TEXT(\"xgear.CCShotBannerAge\"), GXGearCCShotBannerAge, TEXT(\"CC HUD4i（撮る口 17）: 区切りの帯（試合開始・終盤・延長の合図 = 印 + 広がる輪）の歳をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）\"), ECVF_Cheat);\n"
        "\tfloat GShotBannerAgeLogged = -99.f;\n"
        "\t// 🔴 HUD4i 直し ③（HG_parts_audit.md #16）: 倒された時の前の板（見え 4・見え 3 の板）は、リスポーンの画面が出ている間は描かない（前 = 画面のぼかしと暗い板の下に描かれていた）\n"
        "\tint32 GXGearCCH4DeadOld = 0;\n"
        "\tFAutoConsoleVariableRef CVarXGearCCH4DeadOld(TEXT(\"xgear.CCH4DeadOld\"), GXGearCCH4DeadOld, TEXT(\"CC HUD4i: 倒された時の前の板を、リスポーンの画面（HUD4）が出ている間も描くか。0 = 既定 = 描かない / 1 = 前の作り = 画面の下に描く\"));\n"
        "\tint32 GDeadOldDrawn = 0, GDeadOldSkipped = 0; double GDeadOldLogT = -99.0;\n"
        "\t// 🔴 HUD4i 直し ①（HG_parts_audit.md #3）: 細い全円（H3Arc の折れ線 1 本）の 12 時の 1 px の切れ目を閉じる重ね（画面の画素）\n"
        "\tfloat GXGearCCH4ArcClose = 1.5f;\n"
        "\tFAutoConsoleVariableRef CVarXGearCCH4ArcClose(TEXT(\"xgear.CCH4ArcClose\"), GXGearCCH4ArcClose, TEXT(\"CC HUD4i: 細い全円（ミニマップの丸の縁・全体の地図の丸・作戦会議の輪・与えたダメージの印の丸・コアの争奪の金の輪 ほか）の 12 時の切れ目を閉じる重ね（画面の画素・既定 1.5 = リスポーンの外の輪と同じ / 0 = 前 = 1 px の切れ目）\"));\n"
        "\tbool GH4RespTop = false;   // 🔴 HUD4 段 C")

# C. H3Arc
P = rep(P, "\t\tconst float Sw = UE_TWO_PI * Frac + ((Frac >= 0.999f && CloseOvPx > 0.f && R > 1.f) ? CloseOvPx / R : 0.f);\n",
        "\t\tconst float ClosePx = (CloseOvPx > 0.f) ? CloseOvPx : FMath::Max(0.f, GXGearCCH4ArcClose);   // 🔴 HUD4i 直し ①: 呼ぶ側が渡さない全円も閉じる（0 = 前）\n"
        "\t\tconst float Sw = UE_TWO_PI * Frac + ((Frac >= 0.999f && ClosePx > 0.f && R > 1.f) ? ClosePx / R : 0.f);\n")

# D. 倒された時の前の板
P = rep(P, "\t\tif (XGearCCCfg::Hud3Live() && !GH4RespTop) { DrawH3Respawn(Me, G, RemR); }",
        "\t\tconst bool bDeadOldHide = GH4RespTop && GXGearCCH4DeadOld == 0;   // 🔴 HUD4i 直し ③\n"
        "\t\tif (GH4RespTop) { if (bDeadOldHide) { ++GDeadOldSkipped; } else { ++GDeadOldDrawn; } }\n"
        "\t\tif (GH4RespTop && FPlatformTime::Seconds() - GDeadOldLogT >= 2.0)\n"
        "\t\t{\n"
        "\t\t\tGDeadOldLogT = FPlatformTime::Seconds();\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 倒された時の前の板（リスポーンの画面の下）: %s（xgear.CCH4DeadOld %d）｜ 累計 = 描いたフレーム %d・描かなかったフレーム %d\"), bDeadOldHide ? TEXT(\"描かない\") : TEXT(\"🔴 描いた（前の作り）\"), GXGearCCH4DeadOld, GDeadOldDrawn, GDeadOldSkipped);\n"
        "\t\t}\n"
        "\t\tif (XGearCCCfg::Hud3Live() && !GH4RespTop) { DrawH3Respawn(Me, G, RemR); }\n"
        "\t\telse if (bDeadOldHide) { }")

# B. 輪の満ちの材の影を先に揃える（開発の版だけ）
P = rep(P, "\tvoid H4Radial(const TCHAR* Id, float Cx, float Cy, float S, float Frac, const FLinearColor& Col)\n\t{\n\t\tif (!GL || S <= 0.f || Frac <= 0.0005f) { return; }\n",
        "\tvoid H4Radial(const TCHAR* Id, float Cx, float Cy, float S, float Frac, const FLinearColor& Col)\n\t{\n\t\tif (!GL || S <= 0.f || Frac <= 0.0005f) { return; }\n"
        "\t\tXGearCCHudRadialEnsure(TEXT(\"初めて輪を描く時\"));   // 🔴 HUD4i: 開発の版だけ（製品の版は何もしない）\n")
P = rep(P, "\tH4StoreInput(Me);\n\tint32 Bal = 0, Rate = 0, Sel = StSel,",
        "\tif (GetWorld()->GetRealTimeSeconds() > 1.0f) { XGearCCHudRadialEnsure(TEXT(\"世界の始めから 1 秒の後\")); }   // 🔴 HUD4i: 開発の版だけ（製品の版は何もしない）\n"
        "\tH4StoreInput(Me);\n\tint32 Bal = 0, Rate = 0, Sel = StSel,")
# 前置きの宣言（ファイルの頭の include の後）
if "#include \"XGearCCProbe.h\"" not in P:
    i = P.index("#include \"XGearCCCfg.h\"")
    P = P[:i] + "#include \"XGearCCProbe.h\"   // HUD4i（計器の 1 行）\n" + P[i:]
P = rep(P, "using namespace XGearCC;\n", "using namespace XGearCC;\nvoid XGearCCHudRadialEnsure(const TCHAR* Why);   // 🔴 HUD4i（XGearCCHudWidget.cpp）\n")
save("XGearCCHUDLook.cpp", P)

# ---------------- XGearCCHudWidget.cpp ----------------
P = load("XGearCCHudWidget.cpp")
P = rep(P, "#include \"HAL/IConsoleManager.h\"\n",
        "#include \"HAL/IConsoleManager.h\"\n"
        "#include \"MaterialShared.h\"   // 🔴 HUD4i（計器）: 材の影（シェーダー）が揃っているか\n"
        "#if WITH_EDITOR\n#include \"ShaderCompiler.h\"\n#endif\n"
        "\n"
        "// 🔴 HUD4i（Ric 2026-12-18・REPORT_hud4i.md §2）: 開発の版（エディタの -game）は、材の影を「初めて描く時に頼んで、裏で作る」（エンジンの作り = 頼んだフレームは代わりの材で描く）。\n"
        "//    ストアの長押しの輪の満ち（材 M_CC_UI_Radial）は試合の途中で初めて描く = 開発の版だけ、最初の数フレーム 輪が写らなかった（製品の版は影を梱包の時に作ってある = 1 回目から写る）。\n"
        "//    直し = 開発の版だけ、先に影を揃える（UMaterialInterface::EnsureIsComplete）。何も描かない = ほかの HUD の線には触らない。製品の版ではこの関数は何もしない。\n"
        "static int32 GXGearCCH4RadialEnsure = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4RadialEnsure(TEXT(\"xgear.CCH4RadialEnsure\"), GXGearCCH4RadialEnsure, TEXT(\"CC HUD4i（開発の版だけ）: ストアの長押しの輪の満ちの材 M_CC_UI_Radial の影（シェーダー）を先に揃える。1 = 既定 / 0 = 前の作り = 初めて描く時に頼む（最初の数フレーム 輪が写らない）。製品の版では何もしない\"));\n"
        "namespace\n{\n"
        "\tint32 GRadEnsured = 0, GRadDrawN = 0;\n"
        "\tint32 RadShaderComplete(UMaterialInterface* M)   // 1 = 揃っている / 0 = 揃っていない / −1 = 分からない\n"
        "\t{\n"
        "\t\tconst FMaterialResource* R = M ? M->GetMaterialResource(GMaxRHIShaderPlatform) : nullptr;\n"
        "\t\treturn R ? (R->IsGameThreadShaderMapComplete() ? 1 : 0) : -1;\n"
        "\t}\n"
        "\tint32 RadJobsLeft()\n"
        "\t{\n"
        "#if WITH_EDITOR\n"
        "\t\treturn GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : -1;\n"
        "#else\n"
        "\t\treturn -1;\n"
        "#endif\n"
        "\t}\n"
        "}\n"
        "void XGearCCHudRadialEnsure(const TCHAR* Why)\n"
        "{\n"
        "#if WITH_EDITOR\n"
        "\tif (GXGearCCH4RadialEnsure == 0 || GRadEnsured != 0) { return; }\n"
        "\tUMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
        "\tif (!M) { return; }\n"
        "\tGRadEnsured = 1;\n"
        "\tconst int32 C0 = RadShaderComplete(M), J0 = RadJobsLeft();\n"
        "\tconst double T0 = FPlatformTime::Seconds();\n"
        "\tM->EnsureIsComplete();\n"
        "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RAD] 輪の満ちの材の影を先に揃えた（%s・xgear.CCH4RadialEnsure %d）: 揃っていたか %d → %d（1 = 揃っている）・掛かった %.1f ms・待ちの仕事 %d → %d・フレーム %llu\"),\n"
        "\t       Why, GXGearCCH4RadialEnsure, C0, RadShaderComplete(M), (FPlatformTime::Seconds() - T0) * 1000.0, J0, RadJobsLeft(), (unsigned long long)GFrameCounter);\n"
        "#endif\n"
        "}\n")
P = rep(P, "\t\t\tconst int32 k = Pool(RadialMat, RadMids, RadBrushes, RadLast, RadPool++);\n",
        "\t\t\tif (GRadDrawN < 16)   // 🔴 HUD4i（計器）: 輪の満ちを描くよう頼んだ最初の 16 回\n"
        "\t\t\t{\n"
        "\t\t\t\t++GRadDrawN;\n"
        "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RAD] 輪の満ちを頼んだ %d 回目: フレーム %llu・材の影が揃っているか %d・待ちの仕事 %d 個・先に揃えたか %d（xgear.CCH4RadialEnsure %d）\"),\n"
        "\t\t\t\t       GRadDrawN, (unsigned long long)GFrameCounter, RadShaderComplete(RadialMat.Get()), RadJobsLeft(), GRadEnsured, GXGearCCH4RadialEnsure);\n"
        "\t\t\t}\n"
        "\t\t\tconst int32 k = Pool(RadialMat, RadMids, RadBrushes, RadLast, RadPool++);\n")
save("XGearCCHudWidget.cpp", P)

# ---------------- XGearCCHUD.cpp（撃破の印の計器）----------------
P = load("XGearCCHUD.cpp")
P = rep(P, "\t\t\t\t\t\t\tbLookKillAnchored = true;\n",
        "\t\t\t\t\t\t\tbLookKillAnchored = true;\n"
        "\t\t\t\t\t\t\t{\n"
        "\t\t\t\t\t\t\t\t// 🔴 HUD4i（計器）: 撃破の印（相手の位置）の出た時と消えた時。歳 = 手元の時計 − 撃破の行の時刻\n"
        "\t\t\t\t\t\t\t\tconst double NowW = FPlatformTime::Seconds();\n"
        "\t\t\t\t\t\t\t\tif (!GKmOn || Kt < LookKillMarkLastKt)\n"
        "\t\t\t\t\t\t\t\t{\n"
        "\t\t\t\t\t\t\t\t\tGKmOn = true; GKmT0 = NowW; GKmKt0 = Kt;\n"
        "\t\t\t\t\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-KM] 撃破の印 出た: %s ｜ 歳 %.3f 秒・手元の撃破の残り %.3f 秒（2.5 から減る）・役 %d（1 権限 / 3 クライアント）\"), *Vn, Kt, Me->KillFlashT, int32(GetNetMode()));\n"
        "\t\t\t\t\t\t\t\t}\n"
        "\t\t\t\t\t\t\t\tGKmT1 = NowW; GKmKt1 = Kt; GKmA1 = Ak; GKmFlash1 = Me->KillFlashT;\n"
        "\t\t\t\t\t\t\t}\n")
P = rep(P, "\t\t\tLookWorldMark(false);   // 🔴 §5v-2: 世界に付く印はここまで\n",
        "\t\t\tif (GKmOn && !bLookKillAnchored)\n"
        "\t\t\t{\n"
        "\t\t\t\tGKmOn = false;\n"
        "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-KM] 撃破の印 消えた: 出ていた実時間 %.3f 秒 ｜ 歳 %.3f → %.3f 秒・最後の不透明度 %.2f・最後の手元の撃破の残り %.3f 秒 ｜ この瞬間の手元の撃破の残り %.3f 秒\"),\n"
        "\t\t\t\t       GKmT1 - GKmT0, GKmKt0, GKmKt1, GKmA1, GKmFlash1, Me->KillFlashT);\n"
        "\t\t\t}\n"
        "\t\t\tLookWorldMark(false);   // 🔴 §5v-2: 世界に付く印はここまで\n")
i = P.index("static FAutoConsoleVariableRef")
P = P[:i] + "namespace { bool GKmOn = false; double GKmT0 = 0.0, GKmT1 = 0.0; float GKmKt0 = 0.f, GKmKt1 = 0.f, GKmA1 = 0.f, GKmFlash1 = 0.f; }   // 🔴 HUD4i（計器）: 撃破の印の出た時・消えた時\n" + P[i:]
save("XGearCCHUD.cpp", P)

# ---------------- XGearCCProbe.cpp（許可表）----------------
P = load("XGearCCProbe.cpp")
P = rep(P, "\t\t{ TEXT(\"xgear.CCShotBobT\"), 1, ",
        "\t\t{ TEXT(\"xgear.CCShotBannerAge\"), 3, TEXT(\"撮る口 17: 試合開始の合図（印 + 広がる輪）の歳を N 秒へそろえる（見た目だけ・撮る時だけ）\") },\n"
        "\t\t{ TEXT(\"xgear.CCH4ArcClose\"), 3, TEXT(\"細い全円の 12 時の切れ目を閉じる重ね（画面の画素・既定 1.5 / 0 = 前）= 前と後を同じ瞬間で比べる用\") },\n"
        "\t\t{ TEXT(\"xgear.CCH4DeadOld\"), 3, TEXT(\"倒された時の前の板を、リスポーンの画面の下に描くか（0 = 既定 = 描かない / 1 = 前）= 前と後を同じ瞬間で比べる用\") },\n"
        "\t\t{ TEXT(\"xgear.CCShotBobT\"), 1, ")
P = rep(P, "表の Cheat の印の口は 5 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCHudMock）", "表の Cheat の印の口は 6 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCShotBannerAge・CCHudMock）")
save("XGearCCProbe.cpp", P)
commit()
print("OK i1")
