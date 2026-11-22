# -*- coding: utf-8 -*-
"""p243 — p240 の L-3（対象の側にも ConfigSerial > 0）を戻す:
   bot の機体は Configure を通らない（XGearCCGameMode.cpp:346-349 = 生む前に Team・RoleIdx を直に置く = 最初の束に本当の値が入る）= ConfigSerial は 0 のまま。
   → p240 の守りで、bot の味方には影が 1 度も出なくなった（np8: 影なし ↔ 既定 = 1 画素・理由の行は全部 0）。監査役の但し書き「bot の機体の版が 1 以上である事を先に確かめる」を確かめずに入れた。
   見る側（手元の人の機体）の守り MeP->ConfigSerial > 0 は残す（人の機体は Configure を通る）。
   py -3 -X utf8 tools/look/cc_final/p243_revert_target_serial.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCPawn.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in [
    ("MeP->ConfigSerial > 0 && ConfigSerial > 0 && MeP != this && Team == Lt &&", "MeP->ConfigSerial > 0 && MeP != this && Team == Lt &&"),
    ("\t\t\tif (Q->ConfigSerial > 0 && Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }   // p240（L-3）: 設定が届く前の機体は味方と読まない（敵と同じ門へ）\n",
     "\t\t\tif (Q->Team == Lt) { ++GXGearCCSilFrontAlly; bFrontPawn = true; break; }   // 🔴 p243: 対象の側は ConfigSerial を見ない（bot の機体は Configure を通らない = 版 0 のまま・Team は生む前に置かれて最初の束で届く）\n"),
]:
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:80]))
    s = s.replace(a, b)
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p243 ok")
