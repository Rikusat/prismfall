# -*- coding: utf-8 -*-
# PRISMFALL の直し C の証人: bot ごとに 60 秒ごとの行（避けた回数・押し付けられていた秒）。総括は試合の終わり（340 秒）= 240 秒の性能のランでは出ない
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


sub("XGearBotBrain.h",
    "\tdouble AvoidPressSec = 0.0;  // 避ける前に押し付けられていた秒の合計\n",
    "\tdouble AvoidPressSec = 0.0;  // 避ける前に押し付けられていた秒の合計\n"
    "\tfloat AvoidLogT = 0.f;       // 60 秒ごとの証人の行\n"
    "\tdouble PressedSec = 0.0;     // 掃引が止められていた秒の合計（避けている間も含む = 押し付けられていた総量）\n")
sub("XGearBotBrain.cpp",
    "\tif (bAgentMode)\n\t{\n\t\t// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動\n",
    "\t// 🔴 C-2P: bot は動きで避ける = 60 秒ごとの証人（避けた回数・掃引が止められていた秒）。0 回でも行を出す（行が無い = 経路が通っていない）\n"
    "\t{\n"
    "\t\tif (UXGearMovementComponent* MCa = P->GetXGearMovement())\n\t\t{\n"
    "\t\t\tif (MCa->BlockClearSec <= 0.f) { PressedSec += DeltaTime; }\n"
    "\t\t}\n"
    "\t\tAvoidLogT += DeltaTime;\n"
    "\t\tif (AvoidLogT >= 60.f)\n\t\t{\n"
    "\t\t\tAvoidLogT = 0.f;\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[BOT-AVOID] t=%.0f %s: 避けた %d 回（累計）・掃引が止められていた秒 %.1f（累計）/ xgear.BotAvoid %d\"),\n"
    "\t\t\t       HumGM ? HumGM->SessionTime() : -1.f, *P->GetName(), AvoidN, PressedSec, GXGearBotAvoid);\n"
    "\t\t}\n"
    "\t}\n"
    "\tif (bAgentMode)\n\t{\n\t\t// 性格アクション（回転バースト）は共通ロジックを流用しつつエージェント判断で駆動\n")
print("all ok")
