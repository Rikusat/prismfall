# -*- coding: utf-8 -*-
"""C-4H 段 6（資産の役の報告 assets_report6.md §13 の 1）: ShowKitActor に CCK_PXOFF_<ビット> = そのビットが実効のマスクに立っていれば隠す。
  付く類（18 が焼く）= PH_STONE・PXA_S5_STONE_PH_STONE（s6_support 134217728 が入なら隠す = 受けの塔の段 5 の仮の形）/
  PXA_S6_SUPPORT_PH_STONE（s5_stone 67108864 が入なら隠す = 段 5 の資産が替える腕・重り・小屋・受け台の仮の形）。当たりは前のまま（見えだけ）。
  実効のマスク = xgear.CCKitAsset（≥ 0）か、そのアクタの CCK_DEFMASK_（18 が焼いた既定）。読まない前の C++ = 前と同じ（タグが在っても無視）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCGameMode.cpp")
old = ("\tif (Bit > 0)\n"
       "\t{\n"
       "\t\t// 🔴 C-2N-E: 既定 −1 = 18 がタグへ焼いた既定のビット（真実源 = cc_slots.KINDS・値は建てた時の build.json）。タグが無い古いアクタは 31 と同じ\n")
new = ("\t// 🔴 C-4H 段 6: CCK_PXOFF_<ビット> = そのビットが実効のマスクに立っていれば隠す（段 5 / 段 6 の仮の形・残りの写しが資産と重ならない・当たりは前のまま）\n"
       "\t{\n"
       "\t\tconst int32 MaskE = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (DefMask >= 0 ? DefMask : 31);\n"
       "\t\tfor (const FName& T : A->Tags)\n"
       "\t\t{\n"
       "\t\t\tconst FString TS = T.ToString();\n"
       "\t\t\tif (TS.StartsWith(TEXT(\"CCK_PXOFF_\")) && (MaskE & FCString::Atoi(*TS.RightChop(10))) != 0) { return false; }\n"
       "\t\t}\n"
       "\t}\n"
       "\tif (Bit > 0)\n"
       "\t{\n"
       "\t\t// 🔴 C-2N-E: 既定 −1 = 18 がタグへ焼いた既定のビット（真実源 = cc_slots.KINDS・値は建てた時の build.json）。タグが無い古いアクタは 31 と同じ\n")
s = rep(s, old, new, name="pxoff")
# cvar の説明へ段 6 のビット
old2 = "static FAutoConsoleVariableRef CVarXGearCCKitAsset(TEXT(\"xgear.CCKitAsset\"), GXGearCCKitAsset,\n"
assert s.count(old2) == 1
wr(p, s, crlf)
print("ok p73")
