# -*- coding: utf-8 -*-
"""p253c — p253 のビルドの失敗（C4458: 'Owner' がクラスの欄を隠す）= 名前を OwnT / CapT2 に。
   py -3 -X utf8 tools/look/cc_final/p253c_owner_shadow.py"""
import os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
for fn, heads in (("XGearCCBoardView.cpp", ("AXGearCCBoardView::FCCGlow AXGearCCBoardView::SiteGlow(", "void AXGearCCBoardView::TickGlowMix()")), ("XGearCCBoardView.h", ())):
    p = os.path.join(X, fn)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if fn.endswith(".h"):
        a = "FCCGlow SiteGlow(int32 Site, int32 Owner, int32 Cap) const;"
        assert s.count(a) == 1
        s = s.replace(a, "FCCGlow SiteGlow(int32 Site, int32 OwnT, int32 CapT) const;")
    else:
        for h in heads:
            i = s.index(h)
            j = s.index("\n}\n", i) + 3
            body = s[i:j]
            body = re.sub(r"\bOwner\b", "OwnT", body)
            body = re.sub(r"\bCap\b", "CapT", body)
            s = s[:i] + body + s[j:]
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p253c ok")
