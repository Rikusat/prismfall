# -*- coding: utf-8 -*-
"""HUD4h 直し 1（原因 = REPORT_hud4h.md §2・3 = 13463826 に書いた後）: クライアントの時計 Now() を、エンジンの 250 個の平均でなく自前の差しから作る。
  原因: ① クライアントの世界の時計は 1 フレームに 0.4 秒までしか進まない = 長いフレーム（試合の入りの資産の読み 8〜12 秒・試合中の引っ掛かり）で実時間から遅れる
        ② エンジンの差し = 「配られたサーバーの世界の時刻 − 手元の世界の時計」の標本 250 個の平均 = 古い標本を約 30 秒忘れない
  直し: AXGearCCGameState::OnRep_ReplicatedWorldTimeSecondsDouble（エンジンの仮想関数）で標本を自前でも取る。
        自前の差し = 最近 8 個（約 0.9 秒）の標本の最大（標本は届くのが遅れた分だけ小さくなる = 最大がいちばん新しい）。
        最大が今の差しから 0.25 秒より離れた = すぐ合わせる（長いフレームの後・サーバーの長いフレームの後）/ それより小さい差 = 標本ごとに 10 % ずつ寄せる（なめらか）。
        Now() = クライアント（自前の標本が 1 つ以上）= 世界の時計 + 自前の差し / サーバー・1 人・標本の前 = 前と同じ式（GetServerWorldTimeSeconds）。
  戻す口 = xgear.CCClockFix 0（エンジンの平均 = 前）。配る物・口・型は足さない（欄は UPROPERTY でない・クラスの末尾）。片道の遅れは足さない（残り ≈ 片道の遅れ）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = load("XGearCCGameState.h")
H = rep(H, "\tfloat Now() const { return GetServerWorldTimeSeconds(); }\n",
        "\t// 🔴 HUD4h（Ric 2026-12-17・docs/78 §5z-45）: クライアント = 世界の時計 + 自前の差し（最近の標本の最大）/ サーバー・1 人 = 前と同じ（GetServerWorldTimeSeconds）。xgear.CCClockFix 0 = 前（エンジンの 250 個の平均）\n"
        "\tfloat Now() const;\n"
        "\tdouble ClockOwnDelta() const { return bClkOwn ? ClkOwnDelta : 0.; }   // 計器\n")
H = rep(H, "\tstatic AXGearCCGameState* Get(const UWorld* W);\n};\n",
        "\tstatic AXGearCCGameState* Get(const UWorld* W);\n"
        "protected:\n"
        "\tvirtual void OnRep_ReplicatedWorldTimeSecondsDouble() override;   // 🔴 HUD4h: 配られた世界の時刻が届くたび = 自前の標本も取る（エンジンの平均はそのまま回す）\n"
        "private:\n"
        "\t// 🔴 HUD4h: 自前の差し（クライアントの手元だけ・配らない・足した欄 = クラスの末尾）\n"
        "\tdouble ClkRing[8] = { 0., 0., 0., 0., 0., 0., 0., 0. };\n"
        "\tint32 ClkRingN = 0, ClkRingAt = 0, ClkSnapN = 0;\n"
        "\tdouble ClkOwnDelta = 0.;\n"
        "\tbool bClkOwn = false;\n"
        "};\n")
save("XGearCCGameState.h", H)

C = load("XGearCCGameState.cpp")
C = rep(C, "// ════ 🔴 HUD4h（計器・製品では無い）: 時計の行 ════\n",
        "// ════ 🔴 HUD4h 直し 1: クライアントの時計 = 自前の差し ════\n"
        "static int32 GXGearCCClockFix = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockFix(TEXT(\"xgear.CCClockFix\"), GXGearCCClockFix, TEXT(\"CC HUD4h: クライアントの時計 Now() の作り（既定 1 = 自前の差し = 最近 8 個の標本の最大・0.25 秒より離れたらすぐ合わせる / 0 = 前 = エンジンの 250 個の平均 = 長いフレームの後 約 30 秒ずれる）。サーバーと 1 人は変わらない\"));\n"
        "static float GXGearCCClockSnap = 0.25f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCClockSnap(TEXT(\"xgear.CCClockSnap\"), GXGearCCClockSnap, TEXT(\"CC HUD4h: 自前の差しをすぐ合わせる線（秒・既定 0.25）。これより小さい差は標本ごとに 10 % ずつ寄せる\"));\n"
        "float AXGearCCGameState::Now() const\n"
        "{\n"
        "\tif (bClkOwn && GXGearCCClockFix != 0) { if (const UWorld* W = GetWorld()) { return float(W->GetTimeSeconds() + ClkOwnDelta); } }\n"
        "\treturn GetServerWorldTimeSeconds();   // サーバー・1 人・標本の前 = 前と同じ式\n"
        "}\n"
        "void AXGearCCGameState::OnRep_ReplicatedWorldTimeSecondsDouble()\n"
        "{\n"
        "\tSuper::OnRep_ReplicatedWorldTimeSecondsDouble();\n"
        "\tconst UWorld* W = GetWorld();\n"
        "\tif (!W) { return; }\n"
        "\tClkRing[ClkRingAt] = ReplicatedWorldTimeSecondsDouble - W->GetTimeSeconds();\n"
        "\tClkRingAt = (ClkRingAt + 1) % 8;\n"
        "\tClkRingN = FMath::Min(ClkRingN + 1, 8);\n"
        "\tdouble Mx = ClkRing[0];\n"
        "\tfor (int32 i = 1; i < ClkRingN; ++i) { Mx = FMath::Max(Mx, ClkRing[i]); }\n"
        "\tif (!bClkOwn) { ClkOwnDelta = Mx; bClkOwn = true; return; }\n"
        "\tif (FMath::Abs(Mx - ClkOwnDelta) > double(FMath::Max(0.02f, GXGearCCClockSnap)))\n"
        "\t{\n"
        "\t\t++ClkSnapN;\n"
        "\t\tif (XGearCCClockLogSec() > 0.f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK] 自前の差しをすぐ合わせた（%d 回目）: %.3f → %.3f（%+.3f 秒）｜ 世界 %.3f\"), ClkSnapN, ClkOwnDelta, Mx, Mx - ClkOwnDelta, W->GetTimeSeconds()); }\n"
        "\t\tClkOwnDelta = Mx;\n"
        "\t}\n"
        "\telse { ClkOwnDelta += (Mx - ClkOwnDelta) * 0.1; }\n"
        "}\n"
        "\n"
        "// ════ 🔴 HUD4h（計器・製品では無い）: 時計の行 ════\n")
C = rep(C, "｜ 長いフレーム %d・最長 %.3f ｜ フレーム %d\"),", "｜ 長いフレーム %d・最長 %.3f ｜ フレーム %d ｜ 自前の差し %.4f\"),")
C = rep(C, "(Real - S.Real0) - (Wt - S.World0), S.LongFrames, S.MaxFrame, S.Frames);", "(Real - S.Real0) - (Wt - S.World0), S.LongFrames, S.MaxFrame, S.Frames, G->ClockOwnDelta());")
save("XGearCCGameState.cpp", C)
commit()
print("OK hh fix1")
