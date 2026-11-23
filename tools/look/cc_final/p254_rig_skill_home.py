# -*- coding: utf-8 -*-
"""p254 — 撮るリグの skill: が、状態ごとに自機を同じ所へ戻す（P3B_7 = 上〔切〕と下〔入〕でカメラの位置が違った = 突進などで自機が動いたまま次の状態を撮っていた）。
   最初の skill: の時の自機の位置と向きを覚え、2 回目からは、鍵を押す前にそこへ戻す（速度も止める）。
   py -3 -X utf8 tools/look/cc_final/p254_rig_skill_home.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "\t\tMe->Sk = FXGearCCSkillState();\n\t\tMe->Sk.Ult = 100.f;\n"
b = ("\t\t{\n"
     "\t\t\t// p254: 状態ごとに自機を同じ所へ戻す（突進・飛行で動いたまま次の状態を撮ると、切 / 入 でカメラが違う）\n"
     "\t\t\tstatic TWeakObjectPtr<AXGearCCPawn> HomeOf;\n"
     "\t\t\tstatic FVector HomeLoc = FVector::ZeroVector;\n"
     "\t\t\tstatic FRotator HomeRot = FRotator::ZeroRotator;\n"
     "\t\t\tif (HomeOf.Get() != Me) { HomeOf = Me; HomeLoc = Me->GetActorLocation(); HomeRot = Me->GetActorRotation(); }\n"
     "\t\t\telse\n"
     "\t\t\t{\n"
     "\t\t\t\tconst float MovedM = float(FVector::Dist(Me->GetActorLocation(), HomeLoc)) / 100.f;\n"
     "\t\t\t\tif (Me->Move) { Me->Move->StopNow(); }\n"
     "\t\t\t\tMe->SetActorLocationAndRotation(HomeLoc, HomeRot, false, nullptr, ETeleportType::TeleportPhysics);\n"
     "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ skill: 自機を始めの所へ戻した（動いていた %.1f m）\"), MovedM);\n"
     "\t\t\t}\n"
     "\t\t}\n"
     "\t\tMe->Sk = FXGearCCSkillState();\n\t\tMe->Sk.Ult = 100.f;\n")
assert s.count(a) == 1
s = s.replace(a, b)
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p254 ok")
