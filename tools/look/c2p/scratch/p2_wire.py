# -*- coding: utf-8 -*-
# C-2P 段 1: XGearCCExt を CC の GameMode・HUD へつなぐ
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(fn, old, new, count=1):
    p = R + "\\" + fn
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (fn, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", fn, "|", old[:50].replace("\n", " "))


G = "XGearCCGameMode.cpp"
sub(G, '#include "XGearCCTuning.h"\n#include "XGearLook.h"', '#include "XGearCCTuning.h"\n#include "XGearCCExt.h"           // C-2P: 増築の動く部品（可動橋・レリック・仮の形の札）\n#include "XGearLook.h"')
sub(G, "\t\tLayoutFile = F;\n\t\tfor (const FString& Raw : Lines)\n",
    "\t\tLayoutFile = F;\n\t\tXGearCCExt::Reset();   // 🔴 C-2P: 増築の行（bridge・drop・relic・ph）は XGearCCExt が読む\n\t\tfor (const FString& Raw : Lines)\n")
sub(G, "\t\t\t\tFr.OrthoM = (P.Num() > 9) ? Num(9) : 0.f;   // C-2N-B: 設計の描画が平行投影の框（top）\n\t\t\t\tFrames.Add(Fr);\n\t\t\t}\n",
    "\t\t\t\tFr.OrthoM = (P.Num() > 9) ? Num(9) : 0.f;   // C-2N-B: 設計の描画が平行投影の框（top）\n\t\t\t\tFrames.Add(Fr);\n\t\t\t}\n"
    "\t\t\telse\n\t\t\t{\n\t\t\t\tXGearCCExt::ParseRow(P);   // 🔴 C-2P: 知らない行は増築の読み手へ（知らなければ読み飛ばす = 前と同じ）\n\t\t\t}\n")
sub(G, "\tXGearLook::TickWorld(GetWorld(), DeltaSeconds);   // 質感の版（光源を面に ほか）= 世界の見え・全モード共通\n\n\t// ---- CFG が変わったら配る ----\n",
    "\tXGearLook::TickWorld(GetWorld(), DeltaSeconds);   // 質感の版（光源を面に ほか）= 世界の見え・全モード共通\n"
    "\tXGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック\n\n\t// ---- CFG が変わったら配る ----\n")
H = "XGearCCHUD.cpp"
sub(H, '#include "XGearCCGameMode.h"\n', '#include "XGearCCGameMode.h"\n#include "XGearCCExt.h"\n')
sub(H, "\tPut(TEXT(\"1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ\"), Dim);\n",
    "\tPut(TEXT(\"1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ\"), Dim);\n"
    "\tif (XGearCCExt::NumBridges() > 0 || XGearCCExt::NumPlaceholders() > 0)\n"
    "\t{\n"
    "\t\t// 🔴 C-2P: 増築の確認（可動橋の姿・仮の形の数）\n"
    "\t\tconst float Up = XGearCCExt::BridgeUpFrac(0);\n"
    "\t\tPut(FString::Printf(TEXT(\"可動橋 %d 本: %s（xgear.CCBridge 0 立つ / 1 倒れた姿 / 2 倒す）・仮の形 %d 個 = 黄の札（xgear.CCPlaceholder 0 で消す）\"),\n"
    "\t\t                    XGearCCExt::NumBridges(), Up < 0.f ? TEXT(\"—\") : (Up <= 0.001f ? TEXT(\"倒れた姿\") : (Up >= 0.999f ? TEXT(\"立った姿\") : TEXT(\"動いている\"))),\n"
    "\t\t                    XGearCCExt::NumPlaceholders()), Dim);\n"
    "\t}\n"
    "\tXGearCCExt::DrawLabels(Canvas, GetOwningPlayerController());\n")
