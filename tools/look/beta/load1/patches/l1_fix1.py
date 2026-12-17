# -*- coding: utf-8 -*-
"""LOAD1 直し 1（原因 = REPORT_load1.md §1・2 = 664845e8 に書いた後）
  ① 新しいファイル XGearCCPreload.cpp = 効果の先読みを世界を読み込んだ直後（画が出る前）に済ませる（xgear.CCPreloadEarly・-XGearPreloadEarly=0）
  ② 計器 XGearCCFrameRec: 時刻の 0 = プロセスの始まり（GStartTime）・起動のマップの読み込みも記録（ObjectSystemReady から）・
     計器の時だけ働く「入る口」-XGearJoin=<行き先> -XGearJoinAt=<秒>（製品の版は起動の引数の行き先を無視する = 製品の版のクライアントを測る道が無かった）
  ③ 試合の見えの役の帯と見せ弾の材（M_XG_CCViewEmissive）: 読めなかった時に毎フレーム読み直さない（製品の版 = 348 秒で 52,235 回）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

F = load("XGearCCFrameRec.cpp")
F = rep(F, '#include "ShaderPipelineCache.h"\n', '#include "ShaderPipelineCache.h"\n#include "Engine/Engine.h"\n#include "Engine/World.h"\n')
F = rep(F, "\t\tTSet<FName> Marked;\n", "\t\tTSet<FName> Marked;\n\t\tFString JoinAddr;      // 🔴 直し 1 ②: 計器の時だけ働く「入る口」\n\t\tdouble JoinAt = 0.;\n\t\tbool bJoined = false;\n")
F = rep(F, "\t\t++GRec.Frame;\n\t\tRecFlush(false);\n",
        "\t\t++GRec.Frame;\n"
        "\t\tif (!GRec.JoinAddr.IsEmpty() && !GRec.bJoined && GEngine && N - GRec.T0 >= GRec.JoinAt)\n"
        "\t\t{\n"
        "\t\t\t// 🔴 直し 1 ②（計器）: 製品の版は起動の引数の行き先を無視する = 起動のマップが立った後に、ここからサーバーへ入る\n"
        "\t\t\tfor (const FWorldContext& Ctx : GEngine->GetWorldContexts())\n"
        "\t\t\t{\n"
        "\t\t\t\tif (Ctx.WorldType == EWorldType::Game && Ctx.World())\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tGRec.bJoined = true;\n"
        "\t\t\t\t\tGRec.Lines.Add(FString::Printf(TEXT(\"M,%.4f,join_travel\"), N - GRec.T0));\n"
        "\t\t\t\t\tGEngine->SetClientTravel(Ctx.World(), *GRec.JoinAddr, TRAVEL_Absolute);\n"
        "\t\t\t\t\tbreak;\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\tRecFlush(false);\n")
F = rep(F, "FDelayedAutoRegisterHelper GXGearCCFrameRecInit(EDelayedRegisterRunPhase::EndOfEngineInit, []()", "FDelayedAutoRegisterHelper GXGearCCFrameRecInit(EDelayedRegisterRunPhase::ObjectSystemReady, []()")
F = rep(F, "\t\tGRec.T0 = FPlatformTime::Seconds();\n\t\tGRec.LastFlush = GRec.T0;\n",
        "\t\tGRec.T0 = GStartTime;   // 🔴 直し 1 ②: プロセスの始まりからの秒（起動から自機を動かせるまでを同じ物差しで）\n"
        "\t\tGRec.LastFlush = FPlatformTime::Seconds();\n"
        "\t\tFParse::Value(FCommandLine::Get(), TEXT(\"-XGearJoin=\"), GRec.JoinAddr);\n"
        "\t\tFParse::Value(FCommandLine::Get(), TEXT(\"-XGearJoinAt=\"), GRec.JoinAt);\n")
F = rep(F, "//     M,<秒>,<名前>                  印", "//   -XGearJoin=<行き先> [-XGearJoinAt=<秒>] = 計器の時だけ: 起動のマップが立った後、その秒にサーバーへ入る（製品の版の測り用）\n//     M,<秒>,<名前>                  印")
save("XGearCCFrameRec.cpp", F)

H = load("XGearCCCombatView.h")
H = rep(H, "\tUPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;\n", "\tUPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mid;\n\tbool bMidTried = false;   // 🔴 LOAD1: 帯と見せ弾の材を読めなかった時に毎フレーム読み直さない\n")
save("XGearCCCombatView.h", H)
C = load("XGearCCCombatView.cpp")
C = rep(C, "\tif (!Mid)\n\t{\n\t\t// 🔴 段 4: CC の材（21_build_cc_view_emissive.py）。",
        "\tif (!Mid && !bMidTried)\n\t{\n\t\tbMidTried = true;   // 🔴 LOAD1: 1 回だけ試す（製品の版の梱包に無かった時 = 348 秒で 52,235 回 読み直していた）\n\t\t// 🔴 段 4: CC の材（21_build_cc_view_emissive.py）。")
C = rep(C, "\t\t\tMid->SetScalarParameterValue(TEXT(\"OpacityMul\"), 1.f);\n\t\t}\n\t}\n",
        "\t\t\tMid->SetScalarParameterValue(TEXT(\"OpacityMul\"), 1.f);\n\t\t}\n"
        "\t\telse { UE_LOG(LogTemp, Error, TEXT(\"[CC-VIEW] 🔴 帯と見せ弾の材が無い（M_XG_CCViewEmissive）= 梱包の「必ず Cook する置き場」に /Game/XGear/Materials が要る（tools/ue/pkg_config.py --cook-cc-mats）\")); }\n"
        "\t}\n")
save("XGearCCCombatView.cpp", C)
commit()
print("OK l1 fix1")
