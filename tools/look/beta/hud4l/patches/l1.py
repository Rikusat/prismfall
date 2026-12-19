# -*- coding: utf-8 -*-
"""HUD4l 手順 2（Ric 2026-12-19・docs/78 §5z-59「対戦のクライアントの色の仕上げ = そろえる」）: L-A のモードを、網のクライアントでも確認部屋と同じ答えにする。
  - XGearLookLA::Mode(): 規則の側（GameMode）が居ない世界 = 網のクライアント（NM_Client）は、盤面の表 UXGearCCBoard（世界の部品・サーバーにもクライアントにも在る・
    GameMode::IsKitBoard と同じ表を読む）に聞く。表が読まれる前（bLayoutLoaded = false）は前と同じ「掛けない」。
  - 口 xgear.LAClient（既定 1 = 直した形 / 0 = 前の作り = クライアントは掛けない）= 戻す口と、同じランの前と後の重さの測り（xgear.CCHudSeqVar で切り替える）。
  - 読み戻しの行 [LA] を、モードが替わった時にも出し直す（前 = 世代が替わった時の 1 行だけ = クライアントの表が後から読まれると、行が前のモードのままになる恐れ）。
  サーバー（GameMode が居る）・1 人の起動（確認部屋・画素の基準・同じ種の試合）は前と同じ枝を通る = 変わらない。見た目だけ（規則・網・入力に触らない）。
使い方: py -3 -X utf8 l1.py（tools/ue/cpp_src/XGear を直す・2 度当てると止まる）"""
import io
import sys

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearLookLA.cpp"
t = io.open(P, encoding="utf-8-sig").read()
bom = io.open(P, "rb").read(3) == b"\xef\xbb\xbf"
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
if "xgear.LAClient" in t:
    sys.exit("🔴 もう当たっている（xgear.LAClient が在る）")


def rep(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit("🔴 当てる所が %d 個（1 個のはず）: %r" % (n, old[:80]))
    t = t.replace(old, new)


rep('#include "XGearCCGameMode.h"\n',
    '#include "XGearCCBoard.h"         // 🔴 HUD4l: 盤面の表（クライアントにも在る）= 網のクライアントのモード\n#include "XGearCCGameMode.h"\n')

rep('static FAutoConsoleVariableRef CVarXGearLASeqStart(TEXT("xgear.LASeqStart"), GXGearLASeqStart, TEXT("xgear.LASeq を始める秒（起動からの実秒）"));\n',
    'static FAutoConsoleVariableRef CVarXGearLASeqStart(TEXT("xgear.LASeqStart"), GXGearLASeqStart, TEXT("xgear.LASeq を始める秒（起動からの実秒）"));\n'
    '// 🔴 HUD4l（Ric 2026-12-19・docs/78 §5z-59「そろえる」）: 網のクライアント（規則の側 = GameMode が居ない世界）のモードを、盤面の表（UXGearCCBoard）に聞く。\n'
    '//    前 = GameMode に聞いていた = クライアントでは必ず「掛けない」（彩度 1.00・ブルーム 0.68・LUT 無し・挙動のビット 16 も切れていた = HUD4k §2b）\n'
    'static int32 GXGearLAClient = 1;\n'
    'static FAutoConsoleVariableRef CVarXGearLAClient(TEXT("xgear.LAClient"), GXGearLAClient,\n'
    '\tTEXT("HUD4l: 網のクライアントの L-A（色の仕上げ・挙動）。1 = 既定 = 盤面の表に聞く（確認部屋と同じ見え）/ 0 = 前の作り（クライアントは掛けない）。見た目だけ"));\n')

rep('\tint32 GLoggedGen = -1;\n',
    '\tint32 GLoggedGen = -1;\n\tint32 GLastModeSeen = -1;   // 🔴 HUD4l: モードが替わったら読み戻しの行を出し直す\n')

rep('\tif (Cast<AXGearF1GameMode>(W->GetAuthGameMode())) { return GXGearLookTitlePin != 0 ? EMode::None : EMode::PF; }\n\treturn EMode::None;\n}',
    '\tif (Cast<AXGearF1GameMode>(W->GetAuthGameMode())) { return GXGearLookTitlePin != 0 ? EMode::None : EMode::PF; }\n'
    '\t// 🔴 HUD4l: 網のクライアント = GameMode が居ない。盤面の表（世界の部品・サーバーにもクライアントにも在る・GameMode::IsKitBoard と同じ表）に聞く。\n'
    '\t//    表は手元の盤面の見え（AXGearCCBoardView の BeginPlay）が読む = 読まれる前は前と同じ「掛けない」\n'
    '\tif (GXGearLAClient != 0 && W->GetNetMode() == NM_Client)\n'
    '\t{\n'
    '\t\tif (const UXGearCCBoard* Bk = UXGearCCBoard::Get(W)) { if (Bk->bLayoutLoaded && Bk->IsKitBoard()) { return EMode::CC; } }\n'
    '\t}\n'
    '\treturn EMode::None;\n}')

rep('\tif (GLogAt > 0.0 && FPlatformTime::Seconds() >= GLogAt && GLoggedGen != GGen)\n',
    '\t{\n'
    '\t\t// 🔴 HUD4l: モードが替わった（クライアントで盤面の表が読まれた・xgear.LAClient を替えた）= 読み戻しの行を出し直す\n'
    '\t\tconst int32 ModeNow = int32(Mode(W));\n'
    '\t\tif (ModeNow != GLastModeSeen)\n'
    '\t\t{\n'
    '\t\t\tif (GLastModeSeen >= 0) { GLoggedGen = -1; GLogAt = FPlatformTime::Seconds() + 0.5; }\n'
    '\t\t\tGLastModeSeen = ModeNow;\n'
    '\t\t}\n'
    '\t}\n'
    '\tif (GLogAt > 0.0 && FPlatformTime::Seconds() >= GLogAt && GLoggedGen != GGen)\n')

if crlf:
    t = t.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8-sig" if bom else "utf-8", newline="").write(t)
print("✅ 当てた: %s（BOM %s・改行 %s）" % (P, bom, "CRLF" if crlf else "LF"))
