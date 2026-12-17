# -*- coding: utf-8 -*-
"""LOAD1 直し 4: 入りの暗い画面を、準備のフレームが落ち着くまで保つ（xgear.CCEntryCover・既定 1・0 = 前）。
  測り（製品の版・build_l5・rec_t1 / rec_t2・計器 2）:
    ・起動の世界の 2 つ目のフレーム = 458 ms（梱包して最初の 1 本）/ 99〜130 ms（2 本目から）。CC の区間（見えの役・盤面・HUD・機体）は合わせて数 ms・同期の読み込み 0・ゴミ集め 0
      = 描画スレッドの最初の準備（エンジンの数 = 描画 450〜550 ms）。
    ・対戦のクライアントの世界が始まるフレーム = 150〜180 ms（盤面の役の Tick 41 ms + HUD の最初の描き 64〜71 ms ほか）。試合の状態（GameState）が届く前に HUD が 1 回描くと、
      このフレームが「画が出た後」に来る（rec_t2）= 届く順の競り合い。
  = 読み込みを前へ動かすだけでは「画が出た後 100 ms 超え 0」を守れない → 世界を読み込んだ直後に全画面の黒い板（Slate・絵も字も無い）を置き、
    「試合の状態が在る + CC の HUD が 2 回描いた + 60 ms より短いフレームが 3 つ続いた」で 0.2 秒かけて明ける（上限 4 秒 = 壊れても黒いままにしない）。
  CORE CONQUEST のマップだけ・描かない機械は何もしない・入力は通す（HitTestInvisible）。印 = cover_on / cover_off（計器）。切る口 = xgear.CCEntryCover 0・-XGearEntryCover=0"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
P = load("XGearCCPreload.cpp")
P = rep(P, '#include "XGearCCVfx.h"\n', '#include "XGearCCVfx.h"\n#include "XGearCCPreload.h"\n#include "XGearCCGameState.h"\n#include "Containers/Ticker.h"\n#include "Engine/Engine.h"\n#include "Engine/GameViewportClient.h"\n#include "Widgets/Colors/SColorBlock.h"\n')
P = rep(P, "namespace\n{\n\tvoid XGearCCPreloadEarlyRun(UWorld* W)\n",
        "static int32 GXGearCCEntryCover = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCEntryCover(TEXT(\"xgear.CCEntryCover\"), GXGearCCEntryCover, TEXT(\"CC LOAD1: 世界を読み込んだ直後の暗い画面を、準備のフレームが落ち着くまで保つ（既定 1）。0 = 前（読み込みが終わった最初のフレームから画が出る = 直後に長いフレームが見える）\"));\n"
        "static float GXGearCCEntryCoverFade = 0.2f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCEntryCoverFade(TEXT(\"xgear.CCEntryCoverFade\"), GXGearCCEntryCoverFade, TEXT(\"CC LOAD1: 暗い画面が明ける秒（既定 0.2・0 = すぐ）\"));\n"
        "static float GXGearCCEntryCoverMax = 4.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCEntryCoverMax(TEXT(\"xgear.CCEntryCoverMax\"), GXGearCCEntryCoverMax, TEXT(\"CC LOAD1: 暗い画面を保つ上限の秒（既定 4 = 準備が落ち着かなくても明ける）\"));\n"
        "\n"
        "namespace\n{\n"
        "\t// ════ 直し 4: 入りの暗い画面 ════\n"
        "\tstruct FXGearCCEntryCoverSt\n"
        "\t{\n"
        "\t\tTSharedPtr<SWidget> Widget;\n"
        "\t\tTWeakObjectPtr<UWorld> World;\n"
        "\t\tTWeakObjectPtr<UGameViewportClient> Vp;\n"
        "\t\tdouble T0 = 0., LastT = 0., FadeT0 = -1.;\n"
        "\t\tint32 Good = 0, HudDraws = 0;\n"
        "\t\tfloat Alpha = 1.f;\n"
        "\t\tFTSTicker::FDelegateHandle Tick;\n"
        "\t};\n"
        "\tFXGearCCEntryCoverSt GCover;\n"
        "\n"
        "\tvoid XGearCCEntryCoverOff()\n"
        "\t{\n"
        "\t\tif (GCover.Widget.IsValid() && GCover.Vp.IsValid()) { GCover.Vp->RemoveViewportWidgetContent(GCover.Widget.ToSharedRef()); }\n"
        "\t\tGCover.Widget.Reset();\n"
        "\t\tif (GCover.Tick.IsValid()) { FTSTicker::GetCoreTicker().RemoveTicker(GCover.Tick); GCover.Tick.Reset(); }\n"
        "\t}\n"
        "\n"
        "\tbool XGearCCEntryCoverTick(float)\n"
        "\t{\n"
        "\t\tconst double N = FPlatformTime::Seconds();\n"
        "\t\tconst double Dt = N - GCover.LastT;\n"
        "\t\tGCover.LastT = N;\n"
        "\t\tUWorld* W = GCover.World.Get();\n"
        "\t\tif (!W || !GCover.Widget.IsValid()) { XGearCCEntryCoverOff(); return false; }\n"
        "\t\tif (GCover.FadeT0 < 0.)\n"
        "\t\t{\n"
        "\t\t\tconst bool bReady = AXGearCCGameState::Get(W) != nullptr && GCover.HudDraws >= 2;\n"
        "\t\t\tGCover.Good = (bReady && Dt < 0.060) ? GCover.Good + 1 : 0;\n"
        "\t\t\tconst bool bTimeout = N - GCover.T0 > double(FMath::Max(0.2f, GXGearCCEntryCoverMax));\n"
        "\t\t\tif (GCover.Good >= 3 || bTimeout)\n"
        "\t\t\t{\n"
        "\t\t\t\tGCover.FadeT0 = N;\n"
        "\t\t\t\tXGearCCFrameRec::Mark(TEXT(\"cover_off\"), false);\n"
        "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ENTRY] 入りの暗い画面を明ける: 保った %.2f 秒（%s）・HUD の描き %d 回\"), N - GCover.T0, bTimeout ? TEXT(\"🔴 上限で明けた\") : TEXT(\"準備のフレームが落ち着いた\"), GCover.HudDraws);\n"
        "\t\t\t}\n"
        "\t\t\treturn true;\n"
        "\t\t}\n"
        "\t\tconst float Fd = FMath::Max(0.f, GXGearCCEntryCoverFade);\n"
        "\t\tconst float U = Fd > 0.001f ? FMath::Clamp(float(N - GCover.FadeT0) / Fd, 0.f, 1.f) : 1.f;\n"
        "\t\tGCover.Alpha = (1.f - U) * (1.f - U);   // 画が現れる = 減速で明ける\n"
        "\t\tif (U >= 1.f) { XGearCCEntryCoverOff(); return false; }\n"
        "\t\treturn true;\n"
        "\t}\n"
        "\n"
        "\tvoid XGearCCEntryCoverOn(UWorld* W)\n"
        "\t{\n"
        "\t\tXGearCCEntryCoverOff();\n"
        "\t\tstatic int32 CmdV = -2;\n"
        "\t\tif (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT(\"-XGearEntryCover=\"), V)) { CmdV = V; } }\n"
        "\t\tif ((CmdV >= 0 ? CmdV : GXGearCCEntryCover) == 0) { return; }\n"
        "\t\tif (!W || !W->IsGameWorld() || W->GetNetMode() == NM_DedicatedServer || !GEngine || !GEngine->GameViewport || !FApp::CanEverRender()) { return; }\n"
        "\t\tconst AWorldSettings* Ws = W->GetWorldSettings();\n"
        "\t\tif (!Ws || !Ws->DefaultGameMode || !Ws->DefaultGameMode->IsChildOf(AXGearCCGameMode::StaticClass())) { return; }\n"
        "\t\tGCover = FXGearCCEntryCoverSt();\n"
        "\t\tGCover.World = W;\n"
        "\t\tGCover.Vp = GEngine->GameViewport;\n"
        "\t\tGCover.T0 = GCover.LastT = FPlatformTime::Seconds();\n"
        "\t\tGCover.Widget = SNew(SColorBlock).Color_Lambda([]() { return FLinearColor(0.f, 0.f, 0.f, GCover.Alpha); }).Visibility(EVisibility::HitTestInvisible);\n"
        "\t\tGEngine->GameViewport->AddViewportWidgetContent(GCover.Widget.ToSharedRef(), 32000);\n"
        "\t\tGCover.Tick = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&XGearCCEntryCoverTick));\n"
        "\t\tXGearCCFrameRec::Mark(TEXT(\"cover_on\"), false);\n"
        "\t}\n"
        "\n"
        "\tvoid XGearCCPreloadEarlyRun(UWorld* W)\n")
P = rep(P, "\t\tif (!W || !W->IsGameWorld()) { return; }\n\t\tstatic int32 CmdV = -2;\n\t\tif (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT(\"-XGearPreloadEarly=\"), V)) { CmdV = V; } }\n",
        "\t\tXGearCCEntryCoverOn(W);   // 🔴 直し 4: 先に暗い画面（先読みと同じフレームの中 = 間に画は出ない）\n"
        "\t\tif (!W || !W->IsGameWorld()) { return; }\n\t\tstatic int32 CmdV = -2;\n\t\tif (CmdV == -2) { CmdV = -1; int32 V = 0; if (FParse::Value(FCommandLine::Get(), TEXT(\"-XGearPreloadEarly=\"), V)) { CmdV = V; } }\n")
P = P.rstrip("\n") + "\n\nvoid XGearCCEntry::NoteHudDraw() { if (GCover.Widget.IsValid()) { ++GCover.HudDraws; } }\n"
save("XGearCCPreload.cpp", P)
U = load("XGearCCHUD.cpp")
U = rep(U, '#include "XGearCCFrameRec.h"    // LOAD1（計器）\n', '#include "XGearCCFrameRec.h"    // LOAD1（計器）\n#include "XGearCCPreload.h"     // LOAD1 直し 4: 入りの暗い画面\n')
U = rep(U, "\tXGearCCClockTick(GetWorld(), 1);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）\n",
        "\tXGearCCClockTick(GetWorld(), 1);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）\n\tXGearCCEntry::NoteHudDraw();        // 🔴 LOAD1 直し 4: 入りの暗い画面が明ける条件（HUD が描いた回数）\n")
save("XGearCCHUD.cpp", U)
commit()
print("OK l1 fix4")
