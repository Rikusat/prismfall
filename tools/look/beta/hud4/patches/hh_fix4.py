# -*- coding: utf-8 -*-
"""HUD4h 直し 4（網の監査 HUD4h = tools/look/cc_final/net_audit_hud4h.md の気づき 1・4 と 判-2・判-3）
  ① 気づき 1: 直し 3 の「上向きはいつでもすぐ」は、追い付いた後も約 1〜2 秒に 1 回 +14〜18 ms 前へ跳んだ（鋸の形・進む壁の見え 14 m/s で約 25 cm）。
     → 上向きは xgear.CCClockSnapUp（既定 0.04 秒）を越えた時だけすぐ・それより小さい差は上下とも標本ごとに 10 % ずつ（揺れの幅の中はなめらか）
  ② 判-2: Now() のサーバーと 1 人の枝をヘッダの中に戻す（前と同じ式・同じ場所 = float へ丸める位置を変えない）。クライアントの枝だけ .cpp の NowClient()
  ③ 判-3 の計器（製品では無い）: xgear.CCClockStallMs・xgear.CCClockStallAt = サーバーを世界の時刻 At 秒で 1 回わざと止める（時計の行を出している間だけ）
  ④ 気づき 4: 古いコメント（XGearCCGameState.h の頭）を今の作りに"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = load("XGearCCGameState.h")
H = rep(H, "\tfloat Now() const;\n",
        "\tfloat Now() const { if (bClkOwn) { return NowClient(); } return GetServerWorldTimeSeconds(); }   // 🔴 直し 4: サーバー・1 人・標本の前 = 前と同じ式を同じ場所（ヘッダ）に\n"
        "\tfloat NowClient() const;\n")
H = rep(H, "//   時計は全部「サーバーの時刻」（GetServerWorldTimeSeconds）で持つ = 始まった時刻・終わる時刻を配る（N-5）。",
        "//   時計は全部「サーバーの時刻」（Now() = サーバーと 1 人は GetServerWorldTimeSeconds・クライアントは世界の時計 + 自前の差し〔HUD4h = 最近 8 個の標本の最大・xgear.CCClockFix〕）で持つ = 始まった時刻・終わる時刻を配る（N-5）。")
save("XGearCCGameState.h", H)

C = load("XGearCCGameState.cpp")
C = rep(C, "float AXGearCCGameState::Now() const\n"
           "{\n"
           "\tif (bClkOwn && GXGearCCClockFix != 0) { if (const UWorld* W = GetWorld()) { return float(W->GetTimeSeconds() + ClkOwnDelta); } }\n"
           "\treturn GetServerWorldTimeSeconds();   // サーバー・1 人・標本の前 = 前と同じ式\n"
           "}\n",
        "static float GXGearCCClockSnapUp = 0.04f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockSnapUp(TEXT(\"xgear.CCClockSnapUp\"), GXGearCCClockSnapUp, TEXT(\"CC HUD4h 直し 4: 自前の差しを上向きにすぐ合わせる線（秒・既定 0.04）。これより小さい上向きの差は標本ごとに 10 % ずつ（0 = 上向きはいつでもすぐ = 直し 3）\"));\n"
        "float AXGearCCGameState::NowClient() const\n"
        "{\n"
        "\tif (GXGearCCClockFix != 0) { if (const UWorld* W = GetWorld()) { return float(W->GetTimeSeconds() + ClkOwnDelta); } }\n"
        "\treturn GetServerWorldTimeSeconds();   // xgear.CCClockFix 0 = 前（エンジンの平均）\n"
        "}\n")
C = rep(C, "\tif (FMath::Abs(Mx - ClkOwnDelta) > double(FMath::Max(0.02f, GXGearCCClockSnap)))\n",
        "\tif (FMath::Abs(Mx - ClkOwnDelta) > double(FMath::Max(0.02f, GXGearCCClockSnap)) || Mx - ClkOwnDelta > double(FMath::Max(0.f, GXGearCCClockSnapUp)))   // 🔴 直し 4: 上向きは 0.04 秒を越えた時だけすぐ\n")
C = rep(C, "\telse if (Mx > ClkOwnDelta) { ClkOwnDelta = Mx; }   // 🔴 直し 3: 上向き = すぐ（標本は正しい差しを越えない）\n", "")
C = rep(C, "static FAutoConsoleVariableRef CVarXGearCCClockLog(",
        "static float GXGearCCClockStallMs = 0.f, GXGearCCClockStallAt = 50.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockStallMs(TEXT(\"xgear.CCClockStallMs\"), GXGearCCClockStallMs, TEXT(\"CC HUD4h（計器・網の監査 判-3）: サーバーを世界の時刻 xgear.CCClockStallAt 秒で 1 回、この ms だけわざと止める（既定 0・時計の行を出している間だけ・製品では無い）\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockStallAt(TEXT(\"xgear.CCClockStallAt\"), GXGearCCClockStallAt, TEXT(\"CC HUD4h（計器）: サーバーを止める世界の時刻（秒・既定 50）\"), ECVF_Cheat);\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockLog(")
C = rep(C, "\tif (Real - S.LastLog < double(GXGearCCClockLog)) { return; }\n",
        "\tif (Role == 0 && GXGearCCClockStallMs > 0.f && !S.bStalled && Wt >= double(GXGearCCClockStallAt))\n"
        "\t{\n"
        "\t\tS.bStalled = true;\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK] サーバーをわざと止める %.0f ms（xgear.CCClockStallMs = 試しの口）｜ 壁 %.3f・世界 %.3f\"), GXGearCCClockStallMs, Real, Wt);\n"
        "\t\tFPlatformProcess::Sleep(GXGearCCClockStallMs / 1000.f);\n"
        "\t}\n"
        "\tif (Real - S.LastLog < double(GXGearCCClockLog)) { return; }\n")
C = rep(C, "double Real0 = 0., World0 = 0., LastReal = 0., LastLog = -1e9, MaxFrame = 0.; int32 Frames = 0, LongFrames = 0; };",
        "double Real0 = 0., World0 = 0., LastReal = 0., LastLog = -1e9, MaxFrame = 0.; int32 Frames = 0, LongFrames = 0; bool bStalled = false; };")
save("XGearCCGameState.cpp", C)
commit()
print("OK hh fix4")
