# -*- coding: utf-8 -*-
"""p227b — p227 のコンパイルの直し: AActor::Owner を隠す局所の名前（C4458）/ FString::Printf の書式は文字列の定数（三項演算は不可 = C2664）。
   py -3 -X utf8 tools/look/cc_final/p227b_board_v2_fix.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCBoardView.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b, n=1):
    global s
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）: %s" % (s.count(a), n, a[:100]))
    s = s.replace(a, b)


rep("\tconst int32 Owner = (Idx == 0) ? int32(GS->SubOwner0) : int32(GS->SubOwner1);\n"
    "\tconst int32 Cap = (Idx == 0) ? int32(GS->SubCapTeam0) : int32(GS->SubCapTeam1);\n"
    "\tif (Owner >= 0) { G.State = (Owner == Local) ? 1 : 2; G.A = G.B = GlowTeam(Owner); }\n"
    "\tif (GXGearCCSubWobble != 0 && Cap >= 0 && Cap != Owner) { G.bWobble = true; G.B = GlowTeam(Cap); }",
    "\tconst int32 OwnT = (Idx == 0) ? int32(GS->SubOwner0) : int32(GS->SubOwner1);\n"
    "\tconst int32 CapT = (Idx == 0) ? int32(GS->SubCapTeam0) : int32(GS->SubCapTeam1);\n"
    "\tif (OwnT >= 0) { G.State = (OwnT == Local) ? 1 : 2; G.A = G.B = GlowTeam(OwnT); }\n"
    "\tif (GXGearCCSubWobble != 0 && CapT >= 0 && CapT != OwnT) { G.bWobble = true; G.B = GlowTeam(CapT); }")
rep("\t\t\tconst FString N = FString::Printf(BoardV2On(1) ? TEXT(\"M_CCK_%s_CLOUD_SEA\") : TEXT(\"M_CCK_%s_CLOUD_LB\"), **BoardName);",
    "\t\t\tconst FString N = BoardV2On(1) ? FString::Printf(TEXT(\"M_CCK_%s_CLOUD_SEA\"), **BoardName) : FString::Printf(TEXT(\"M_CCK_%s_CLOUD_LB\"), **BoardName);")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p227b ok")
