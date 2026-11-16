# -*- coding: utf-8 -*-
# C-2P 段 1（実走 rig11a）: 坂の周回の 2 回目 = 橋を倒す指示と機体の置き直しが同じ刻みだった
#   → 指示は次の刻みの XGearCCExt::Tick で効く = 置いた時点で葉はまだ立っている = 葉の付け根に置いた機体が立った葉に重なり、押し出しで 52m 上へ飛ばされた
#     （始めの「降下」= 落差 46.2m・継ぎ目の超過 48.1cm・2cm 超 291 フレーム × 2 機 = ゲート ❌）
#   → 先に橋を倒し、0.5 秒待ってから機体を置く。壁・床に近い面の数は周回の始めに 0 へ（前の段の数を持ち越さない）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


G = "XGearCCGameMode.cpp"
sub(G,
    "\tif (RigPhase == 0)\n\t{\n\t\tSlopePawns.Reset();\n\t\tSlopeLoop.Reset();\n",
    "\tif (RigPhase == 0)\n\t{\n"
    "\t\tif (RigStep == 13)\n\t\t{\n"
    "\t\t\t// 🔴 C-2P: 2 回目 = 先に可動橋を倒し、0.5 秒待ってから機体を置く。橋の指示は次の刻みの XGearCCExt::Tick で効く =\n"
    "\t\t\t//    同じ刻みで置くと葉はまだ立っていて、葉の付け根に置いた機体が立った葉に重なり、押し出しで上へ飛ばされた（実走 rig11a = 落差 46.2m の「降下」・継ぎ目の超過 48.1cm）\n"
    "\t\t\tif (!bSlopeBridgeArmed)\n\t\t\t{\n"
    "\t\t\t\tbSlopeBridgeArmed = true;\n"
    "\t\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t\t{\n"
    "\t\t\t\t\tSlopeBridgeWas = CvBr->GetInt();\n"
    "\t\t\t\t\tCvBr->SetWithCurrentPriority(1);\n"
    "\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目: 可動橋を倒した姿へ（xgear.CCBridge %d → 1・終わりに戻す）・0.5 秒待ってから機体を置く\"), SlopeBridgeWas);\n"
    "\t\t\t\t}\n"
    "\t\t\t\tRigT = 0.f;\n\t\t\t\treturn;\n\t\t\t}\n"
    "\t\t\tif (RigT < 0.5f) { return; }\n"
    "\t\t}\n"
    "\t\tSlopePawns.Reset();\n\t\tSlopeLoop.Reset();\n")
sub(G,
    "\t\t\tFrom = NL - SlopePawns.Num();\n"
    "\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t{\n"
    "\t\t\t\tSlopeBridgeWas = CvBr->GetInt();\n"
    "\t\t\t\tCvBr->SetWithCurrentPriority(1);\n"
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目: 可動橋を倒した姿へ（xgear.CCBridge %d → 1・終わりに戻す）\"), SlopeBridgeWas);\n"
    "\t\t\t}\n\t\t}\n",
    "\t\t\tFrom = NL - SlopePawns.Num();\n\t\t}\n")
sub(G,
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）\"), NL, SlopePawns.Num());\n"
    "\t\t\t\tRigNext();\n",
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）\"), NL, SlopePawns.Num());\n"
    "\t\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\"))) { CvBr->SetWithCurrentPriority(SlopeBridgeWas); }\n"
    "\t\t\t\tbSlopeBridgeArmed = false;\n"
    "\t\t\t\tRigNext();\n")
sub(G,
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目 終わり: 可動橋を元の姿へ（xgear.CCBridge %d）\"), SlopeBridgeWas);\n",
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SLOPE] 2 回目 終わり: 可動橋を元の姿へ（xgear.CCBridge %d）\"), SlopeBridgeWas);\n"
    "\t\t\t\tbSlopeBridgeArmed = false;\n")
sub(G,
    "\t\t\tP->Move->DropCount = 0;\n\t\t\tP->Move->DropEdgeHoldTicks = 0;\n",
    "\t\t\tP->Move->DropCount = 0;\n\t\t\tP->Move->DropEdgeHoldTicks = 0;\n"
    "\t\t\tP->Move->WallHits = 0;      // 🔴 C-2P: 前の段（経路の到達）の数を持ち越さない（1 回目の表で自機だけ 壁 63 回 = 経路の合計だった）\n"
    "\t\t\tP->Move->FloorHits = 0;\n")
sub("XGearCCGameMode.h",
    "\tint32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge\n",
    "\tint32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge\n"
    "\tbool bSlopeBridgeArmed = false;         // 2 回目: 橋を倒す指示を出した（0.5 秒待ってから機体を置く）\n")
print("all ok")
