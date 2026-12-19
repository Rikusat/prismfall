# -*- coding: utf-8 -*-
"""HUD4l 手順 2 の続き（cv1 の確かめで見つけた 2 つ目の元）: 網のクライアントの描き方を、確認部屋（1 人の起動）と同じ「v13 の軽い描き方」にそろえる。
  元 = AXGearGameMode::BeginPlay（XGearGameMode.cpp 286〜310・v13）が r.Lumen.DiffuseIndirect.Allow 0・r.Lumen.Reflections.Allow 0 を置く = GameMode はサーバーと 1 人にしか居ない
     → 手の行で直に入るクライアント（BP197）だけ、Lumen の光の回り込み・映り込みが入ったまま描いていた（[LOOK-WORLD] = クライアント 1・1 / 確認部屋 0・0）。
     影（r.Shadow.Virtual.Enable）は、確認部屋も盤面の見え（L-B の影のビット）が 1 に戻す = 両方とも 1 = 触らない。
  直し = xgear.LAClient をビットに分ける: 1 = L-A のモード（l1）/ 2 = v13 の軽い描き方（この直し）。既定 3 / 0 = 前の作り。xgear.HighQuality 1 なら軽い描き方は置かない（GameMode と同じ決まり）。
     クライアントの世界でだけ、値が違う時だけ書く（GameMode と同じ GEngine->Exec）。2 を切った時は、最初に見た値へ戻す（同じランの前と後の測りのため）。書いたら [LA-CLIENT] の行。
使い方: py -3 -X utf8 l2.py（l1 の後に当てる・2 度当てると止まる）"""
import io
import sys

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearLookLA.cpp"
t = io.open(P, encoding="utf-8").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
if "[LA-CLIENT]" in t:
    sys.exit("🔴 もう当たっている（[LA-CLIENT] が在る）")
if "xgear.LAClient" not in t:
    sys.exit("🔴 l1 が当たっていない")


def rep(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit("🔴 当てる所が %d 個（1 個のはず）: %r" % (n, old[:90]))
    t = t.replace(old, new)


rep('#include "Engine/World.h"\n', '#include "Engine/Engine.h"         // 🔴 HUD4l: GEngine->Exec（クライアントの描き方）\n#include "Engine/World.h"\n')

rep('extern int32 GXGearLookTitlePin;   // XGearLook.cpp: TITLE の凍結（§24）の間 1\n',
    'extern int32 GXGearLookTitlePin;   // XGearLook.cpp: TITLE の凍結（§24）の間 1\n'
    'extern int32 GXGearHighQuality;    // XGearGameMode.cpp: v13 の描画品質（0 = 軽い描き方 = 既定）\n')

rep('\tTEXT("HUD4l: 網のクライアントの L-A（色の仕上げ・挙動）。1 = 既定 = 盤面の表に聞く（確認部屋と同じ見え）/ 0 = 前の作り（クライアントは掛けない）。見た目だけ"));\n',
    '\tTEXT("HUD4l: 網のクライアントの見えを確認部屋にそろえる（ビット）。1 = L-A のモードを盤面の表に聞く（色の仕上げ・挙動）/ 2 = v13 の軽い描き方（Lumen の光の回り込みと映り込みを切る = GameMode が置く物）。"\n'
    '\t     "既定 3 / 0 = 前の作り。見た目だけ（クライアントの世界でだけ効く）"));\n')
rep('static int32 GXGearLAClient = 1;\n', 'static int32 GXGearLAClient = 3;\n')

rep('\tif (GXGearLAClient != 0 && W->GetNetMode() == NM_Client)\n',
    '\tif ((GXGearLAClient & 1) != 0 && W->GetNetMode() == NM_Client)\n')

rep('void XGearLookLA::TickWorld(UWorld* W, float Dt)\n{\n\tif (!W) { return; }\n',
    'void XGearLookLA::TickWorld(UWorld* W, float Dt)\n{\n\tif (!W) { return; }\n'
    '\t// 🔴 HUD4l: 網のクライアントの描き方 = v13 の軽い描き方（AXGearGameMode::BeginPlay と同じ 2 つ）。GameMode はクライアントに居ない = 手の行で直に入る\n'
    '\t//    クライアントだけ Lumen が入ったまま描いていた（確認部屋と違う見え・重い）。ビット 2 を切った時は、最初に見た値へ戻す\n'
    '\tif (W->GetNetMode() == NM_Client && GEngine)\n'
    '\t{\n'
    '\t\tstatic IConsoleVariable* CvLd = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.Allow"));\n'
    '\t\tstatic IConsoleVariable* CvLr = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.Reflections.Allow"));\n'
    '\t\tstatic int32 OrigLd = -1, OrigLr = -1;\n'
    '\t\tif (CvLd && CvLr)\n'
    '\t\t{\n'
    '\t\t\tif (OrigLd < 0) { OrigLd = CvLd->GetInt(); OrigLr = CvLr->GetInt(); }\n'
    '\t\t\tconst bool bLite = (GXGearLAClient & 2) != 0 && GXGearHighQuality == 0;\n'
    '\t\t\tconst int32 WantLd = bLite ? 0 : OrigLd, WantLr = bLite ? 0 : OrigLr;\n'
    '\t\t\tif (CvLd->GetInt() != WantLd || CvLr->GetInt() != WantLr)\n'
    '\t\t\t{\n'
    '\t\t\t\tGEngine->Exec(W, *FString::Printf(TEXT("r.Lumen.DiffuseIndirect.Allow %d"), WantLd));\n'
    '\t\t\t\tGEngine->Exec(W, *FString::Printf(TEXT("r.Lumen.Reflections.Allow %d"), WantLr));\n'
    '\t\t\t\tUE_LOG(LogTemp, Warning, TEXT("[LA-CLIENT] 網のクライアントの描き方: r.Lumen.DiffuseIndirect.Allow → %d・r.Lumen.Reflections.Allow → %d（読み戻し %d・%d ｜ 最初の値 %d・%d ｜ xgear.LAClient %d・xgear.HighQuality %d）"),\n'
    '\t\t\t\t       WantLd, WantLr, CvLd->GetInt(), CvLr->GetInt(), OrigLd, OrigLr, GXGearLAClient, GXGearHighQuality);\n'
    '\t\t\t}\n'
    '\t\t}\n'
    '\t}\n')

if crlf:
    t = t.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(t)
print("✅ 当てた: %s" % P)
