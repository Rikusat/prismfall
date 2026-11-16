# -*- coding: utf-8 -*-
import io, os, sys
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))), "tools", "ue", "cpp_src", "XGear")
REPO = os.path.dirname(os.path.dirname(SRC.rstrip(os.sep))).rsplit(os.sep + "tools", 1)[0]
def rd(name, base=None):
    p = os.path.join(base or SRC, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    return raw.decode("utf-8").replace("\r\n", "\n"), crlf, p
def wr(p, s, crlf):
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
def rep(s, old, new, n=1, name=""):
    c = s.count(old)
    if c != n:
        raise SystemExit("PATCH FAIL %s: expected %d found %d :: %r" % (name, n, c, old[:90]))
    return s.replace(old, new)
