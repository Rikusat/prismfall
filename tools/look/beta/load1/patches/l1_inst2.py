# -*- coding: utf-8 -*-
"""LOAD1 計器 2: 起動の世界の 2 つ目のフレーム（製品の版 130〜286 ms・同期の読み込み 0・ゴミ集め 0）の中身を分ける。
  ① F の行に、前のフレームのゲームスレッド・描画スレッド・RHI スレッドの ms（エンジンの GGameThreadTime ほか）を足す
  ② 区間の時間 S,<秒>,<名前>,<ms>（XGearCCFrameRec::FScope・2 ms 以上だけ書く・計器が切の時は時刻も取らない）
     = 試合の見えの役の Tick（cv_tick）・盤面の見えの役の Tick（bv_tick）・HUD の描き（hud_draw）・HUD のウィジェットの描き（hud_paint）・機体の Tick（pawn_tick）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
H = load("XGearCCFrameRec.h")
H = rep(H, "\tvoid Mark(const TCHAR* Name, bool bOnce = true);     // 印を 1 行（bOnce = 同じ名前は起動の間に 1 回だけ）\n",
        "\tvoid Mark(const TCHAR* Name, bool bOnce = true);     // 印を 1 行（bOnce = 同じ名前は起動の間に 1 回だけ）\n"
        "\t// 区間の時間（2 ms 以上の時だけ S の行を書く）。計器が切 = 何もしない\n"
        "\tstruct FScope\n"
        "\t{\n"
        "\t\tconst TCHAR* Name;\n"
        "\t\tdouble T0;\n"
        "\t\texplicit FScope(const TCHAR* InName);\n"
        "\t\t~FScope();\n"
        "\t};\n")
save("XGearCCFrameRec.h", H)
F = load("XGearCCFrameRec.cpp")
F = rep(F, '#include "ShaderPipelineCache.h"\n', '#include "ShaderPipelineCache.h"\n#include "RenderCore.h"\n#include "RenderTimer.h"\n')
F = rep(F, "\t\tGRec.Lines.Add(FString::Printf(TEXT(\"F,%llu,%.4f,%.2f,%d\"), GRec.Frame, N - GRec.T0, Dt, FShaderPipelineCache::NumPrecompilesRemaining()));\n",
        "\t\tGRec.Lines.Add(FString::Printf(TEXT(\"F,%llu,%.4f,%.2f,%d,%.2f,%.2f,%.2f\"), GRec.Frame, N - GRec.T0, Dt, FShaderPipelineCache::NumPrecompilesRemaining(),\n"
        "\t\t\tFPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime)));   // 🔴 計器 2: 前のフレームのスレッドごとの ms\n")
F = F.rstrip("\n") + "\n\nXGearCCFrameRec::FScope::FScope(const TCHAR* InName) : Name(InName), T0(GRec.bOn ? FPlatformTime::Seconds() : -1.0) {}\nXGearCCFrameRec::FScope::~FScope()\n{\n\tif (T0 < 0.0) { return; }\n\tconst double Ms = (FPlatformTime::Seconds() - T0) * 1000.0;\n\tif (Ms >= 2.0) { GRec.Lines.Add(FString::Printf(TEXT(\"S,%.4f,%s,%.2f\"), T0 - GRec.T0, Name, Ms)); }\n}\n"
save("XGearCCFrameRec.cpp", F)
for fn, sig, nm, inc in (
        ("XGearCCCombatView.cpp", "void AXGearCCCombatView::Tick(float DeltaSeconds)\n{\n", "cv_tick", '#include "XGearCCCombatView.h"\n'),
        ("XGearCCBoardView.cpp", "void AXGearCCBoardView::Tick(float DeltaSeconds)\n{\n", "bv_tick", '#include "XGearCCBoardView.h"\n'),
        ("XGearCCPawn.cpp", "void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n", "pawn_tick", '#include "XGearCCPawn.h"\n'),
        ("XGearCCHUD.cpp", "void AXGearCCHUD::DrawHUD()\n{\n", "hud_draw", None)):
    S = load(fn)
    S = rep(S, sig, sig + "\tXGearCCFrameRec::FScope RecSc(TEXT(\"%s\"));   // LOAD1（計器 2・製品の版でも動く・計器が切 = 何もしない）\n" % nm)
    if inc:
        S = rep(S, inc, inc + '#include "XGearCCFrameRec.h"   // LOAD1（計器）\n')
    save(fn, S)
W = load("XGearCCHudWidget.cpp")
W = rep(W, '#include "XGearCCHudWidget.h"\n', '#include "XGearCCHudWidget.h"\n#include "XGearCCFrameRec.h"   // LOAD1（計器）\n')
W = rep(W, "int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& LiIn, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const\n{\n",
        "int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& LiIn, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const\n{\n"
        "\tXGearCCFrameRec::FScope RecSc(TEXT(\"hud_paint\"));   // LOAD1（計器 2）\n")
save("XGearCCHudWidget.cpp", W)
commit()
print("OK l1 inst2")
