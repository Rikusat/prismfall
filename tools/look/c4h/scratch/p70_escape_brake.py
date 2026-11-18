# -*- coding: utf-8 -*-
"""C-4H 段 6: 落とし口の試しの決まりの陰性対照（エンジンの中）= xgear.CCHatchRigEscape 2 = 内部の段差に着地（保留）の間はブレーキで止まる
（人が抜けようとしない = 戻れない）→ 保留が 6 秒で閉じない = 「🔴 内部の床へ戻らない」→ その試しは 🔴・降下の行は ❌ になること。
保留の無い試し（内部の床に直に着地・縁へ戻る）は前と同じ（真っ直ぐ押す）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCGameMode.cpp")
old = ("\t\tif ((bPend || bHatchPendSeen) && GXGearCCHatchRigEscape != 0)\n")
new = ("\t\tif (bPend && GXGearCCHatchRigEscape == 2)   // 陰性対照: 保留の間は止まる（抜けようとしない）\n"
       "\t\t{\n"
       "\t\t\tif (!T.bKeys) { P->SetDrive(0.f, 0.f, true); }\n"
       "\t\t}\n"
       "\t\telse if ((bPend || bHatchPendSeen) && GXGearCCHatchRigEscape == 1)\n")
s = rep(s, old, new, name="phase4 esc2")
old = ("\tTEXT(\"CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す（陰性対照 = 戻れない事を 🔴 で数えるか）\"));\n")
new = ("\tTEXT(\"CC 落とし口の入り方の行列（段 17）・C-4H 段 6: 内部の段差（遮蔽の上・結晶の輪の根元）に着地したら、内部の床へ戻るまで人のようにコアの中心へ舵を切る（1 = 既定）/ 0 = 前と同じ真っ直ぐ押す / 2 = 陰性対照 = 保留の間はブレーキで止まる（戻れない = 🔴 で数えるか）\"));\n")
s = rep(s, old, new, name="cvar text")
wr(p, s, crlf)
# 表示の直し: 段差から降りた着地の行が「内部の床 0.00 ± 0.3」と出た（落とし口の無い落ち始め = 落とし口の表の床を使っていた）→ 内部の床の高さを出す
s, crlf, p = rd("XGearCCPawn.cpp")
s = rep(s, "LandFloorM, bHatch ? HZFloor : 0.f, FloorZM, *FloorWhat,", "LandFloorM, bZFi ? ZFi : 0.f, FloorZM, *FloorWhat,", name="land log floor")
wr(p, s, crlf)
print("ok p70")
