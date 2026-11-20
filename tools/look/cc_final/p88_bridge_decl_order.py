# -*- coding: utf-8 -*-
"""p87 の続き: 足跡の数の宣言を、使う所（Reset）より前へ移す（p87 のままではビルドが通らない = 'GBrParamLogged' が未宣言）。p87 の道具の方も同じ形に直す。"""
import io
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DECL = ("	// 🔴 段 4 波 4: 足跡の数 = 配置ファイルの param（bridge_w・bridge_head_w・bridge_head_len・bridge_thick）。Tick が読む。無ければこの既定（盤面 B の設計の数）\n"
        "	float GBrWCm = 1000.f, GBrHeadWCm = 1800.f, GBrHeadLenCm = 900.f, GBrThickCm = 160.f;\n"
        "	bool GBrParamLogged = false;\n"
        "	int32 GXGearCCBridgeFallRule = 1;\n")
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCExt.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
assert s.count(DECL) == 1, s.count(DECL)
s = s.replace(DECL, "")
anchor = "	TArray<FBridge> GBridges;\n"
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + DECL)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok XGearCCExt.cpp")
