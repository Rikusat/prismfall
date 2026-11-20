# -*- coding: utf-8 -*-
"""§5k-3 の計器の続き: [CC-DECOY-TAB] を機会 0 でも必ず出す（空振りを見えるように）+ 名札の同じ機体が 2 以上の回りの数と、そのときのコアの内部の数の内訳（0 / 1 / 2 以上）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)
edit("XGearCCRules.h", [("	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0;\n", "	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0, TabMulti = 0, TabIn0 = 0, TabIn2 = 0;\n")])
edit("XGearCCRules.cpp", [
    ("		if (NSame < 2 || NIn != 1) { continue; }   // 分身が居ない・内部がちょうど 1 でない = 機会でない\n",
     "		if (NSame < 2) { continue; }   // 分身が居ない\n"
     "		++TabMulti;\n"
     "		if (NIn == 0) { ++TabIn0; continue; }\n"
     "		if (NIn >= 2) { ++TabIn2; continue; }   // 内部がちょうど 1 でない = 機会でない\n"),
    ("	if (TabOpp == 0 && TabHit == 0) { return; }\n	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り ｜ 敵の行の欄 = %s\"),\n	       Why, TabHit, TabHitReal, TabOpp,",
     "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り（名札の同じ機体が 2 以上 %d 回り = 内部 0 が %d・2 以上が %d）｜ 敵の行の欄 = %s\"),\n	       Why, TabHit, TabHitReal, TabOpp, TabMulti, TabIn0, TabIn2,"),
])
print("ok p116")
